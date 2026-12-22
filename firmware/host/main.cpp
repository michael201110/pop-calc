#include "sim_motor.hpp"
#include "pc/input.hpp"
#include "pc/runtime.hpp"
#include "allocation.hpp"
#include "command_input.hpp"
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <atomic>
#include <thread>
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
namespace {
bool ppm(const pc::Framebuffer &f, const std::string &path) {
    auto temporary=path+".tmp";
    std::ofstream out(temporary, std::ios::binary | std::ios::trunc);
    if (!out)
        return false;
    out << "P6\n" << f.width() << ' ' << f.height() << "\n255\n";
    // One buffered write avoids hundreds of thousands of tiny stream writes
    // (which are very slow on some drives and would delay input servicing).
    std::vector<unsigned char> pixels(static_cast<std::size_t>(f.width()) * f.height() * 3);
    std::size_t pos = 0;
    for (int y = 0; y < f.height(); ++y)
        for (int x = 0; x < f.width(); ++x) {
            auto c = f.at(x, y);
            pixels[pos++] = static_cast<unsigned char>(((c >> 11) & 31) * 255 / 31);
            pixels[pos++] = static_cast<unsigned char>(((c >> 5) & 63) * 255 / 63);
            pixels[pos++] = static_cast<unsigned char>((c & 31) * 255 / 31);
        }
    out.write(reinterpret_cast<const char *>(pixels.data()), static_cast<std::streamsize>(pixels.size()));
    out.close();if(!out)return false;
#ifdef _WIN32
    return MoveFileExA(temporary.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING)!=0;
#else
    return std::rename(temporary.c_str(),path.c_str())==0;
#endif
}
} // namespace
int main(int argc, char **argv) {
    std::string file = argc > 1 ? argv[1] : "frame.ppm";
    pc::FileSessionStore store(argc>4?argv[4]:file+".session");
    pc::SessionJournal journal(store);
    const char *photo_setting=std::getenv("POPCALC_PHOTO_DIR");
    pc::FilePhotoStore photo_store(photo_setting?photo_setting:(argc>4?std::string(argv[4]):file+".session")+".photos");
    pc::PhotoRepository photos(photo_store);
    SimulatedCameraMotor simulated_camera;
    // The simulated carriage still runs the firmware CameraMotion state machine,
    // with a wider service gap so a host scheduling stall is not reported as a motor timeout.
    pc::CameraMotionLimits camera_limits;
    camera_limits.service_gap_ms = 500;
    pc::Runtime runtime(true,&journal,false,&simulated_camera,&photos,camera_limits);
    runtime.start();
    std::atomic<bool> stop{false},storage_stop{false};
    pc::Framebuffer frame;
    pc::Keyboard keyboard;
    std::array<bool, 49> raw{};
    uint64_t now = 0;
    pc::Status side_status=pc::Status::Ok;
    runtime.side_button_sample(true,now,side_status);
    int width = argc > 2 ? std::atoi(argv[2]) : 800, height = argc > 3 ? std::atoi(argv[3]) : 480;
    if (!(((width == 800 || width == 854) && height == 480) || (width == 1024 && height == 600) ||
          (width == 1280 && height == 720)) ||
        !frame.allocate(width, height, 1843200)) {
        std::cerr << "Framebuffer allocation failed\n";
        return 2;
    }
    std::thread worker([&] {while(!stop) {if(!runtime.work_once())std::this_thread::sleep_for(std::chrono::milliseconds(5));}});
    std::thread storage_worker([&] {while(!storage_stop) {if(!runtime.storage_once())std::this_thread::sleep_for(std::chrono::milliseconds(5));}});
    auto drain = [&]() {
        pc::KeyEvent e;
        while (keyboard.pop(e))
            runtime.key(e);
    };
    auto update = [&]() {
        keyboard.update(raw, now);
        now += pc::Keyboard::debounce_ms;
        keyboard.update(raw, now);
        drain();
    };
    bool side_low = false;
    auto side_release = [&]() {
        if (!side_low) return false;
        side_low = false;
        runtime.side_button_sample(true,++now,side_status);
        now += pc::SideButton::debounce_ms;
        return runtime.side_button_sample(true,now,side_status);
    };
    auto side_press = [&]() {
        side_release();
        side_low = true;
        runtime.side_button_sample(false,++now,side_status);
        now += pc::SideButton::debounce_ms;
        return runtime.side_button_sample(false,now,side_status);
    };
    double dispatch_ms = 0;
    bool delivery_failed=false;
    auto render = [&](pc::Status status = pc::Status::Ok,bool reply=true) {
        runtime.update(uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()));
        bool changed=runtime.render(frame);
        if(changed||delivery_failed)delivery_failed=!ppm(frame,file);
        if(delivery_failed)status=pc::Status::IoError;
        if(!reply)return true;
        auto json = runtime.json();
        json.pop_back();
        std::cout << json << ",\"dispatch_ms\":" << dispatch_ms << ",\"render_width\":" << width
                  << ",\"render_height\":" << height
                  << ",\"cpp_new_live_bytes\":" << pc_allocation_live() << ",\"cpp_new_peak_bytes\":" << pc_allocation_peak() << ",\"cpp_new_calls\":" << pc_allocation_calls()
                  << ",\"framebuffer_bytes\":" << width * height * 2 << ",\"command_status\":\""
                  << pc::status_name(status) << "\"}" << std::endl;
        return true;
    };
    auto finish = [&] {
        runtime.shutdown();stop=true;worker.join();
        while(runtime.storage_pending()) {runtime.update(now);std::this_thread::sleep_for(std::chrono::milliseconds(1));}
        storage_stop=true;storage_worker.join();
    };
    if (!render()) {finish();return 3;}
    std::string line;CommandInput input;
    auto next_idle=std::chrono::steady_clock::now();
    auto last_input_clock=next_idle;
    while(true) {
        auto input_event=input.poll(line);
        if(input_event==CommandInput::Event::End)break;
        if(input_event==CommandInput::Event::None) {
            if(std::chrono::steady_clock::now()>=next_idle) {
                auto clock=std::chrono::steady_clock::now();
                auto elapsed=std::chrono::duration_cast<std::chrono::milliseconds>(clock-last_input_clock).count();
                if(elapsed>0) {now+=uint64_t(elapsed);last_input_clock=clock;keyboard.update(raw,now);drain();}
                render(pc::Status::Ok,false);next_idle=std::chrono::steady_clock::now()+std::chrono::milliseconds(5);
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));continue;
        }
        if(line.size()>512) {render(pc::Status::Invalid);continue;}
        auto dispatch_start = std::chrono::steady_clock::now();
        if (line == "quit")
            break;
        pc::Status status = pc::Status::Invalid;
        if (line.rfind("tap ", 0) == 0 || line.rfind("down ", 0) == 0 ||
            line.rfind("up ", 0) == 0) {
            std::istringstream in(line);
            std::string op;
            int id;
            if (in >> op >> id && id >= 1 && id <= 49) {
                raw[id - 1] = op != "up";
                update();
                if (op == "tap") {
                    raw[id - 1] = false;
                    ++now;
                    update();
                }
                status = pc::Status::Ok;
            }
        } else if (line == "side tap" || line == "side down" || line == "side up") {
            // Host-only simulated input, with the same active-low debounce path.
            if (line == "side up") {
                status = side_release() ? side_status : pc::Status::Ok;
            } else {
                side_press();
                status = line=="side tap" && side_release() ? side_status : pc::Status::Ok;
            }
        } else if (line.rfind("tick ", 0) == 0) {
            std::istringstream in(line.substr(5));
            uint64_t ms;
            if (in >> ms && ms <= 10000) {
                now += ms;
                keyboard.update(raw, now);
                drain();
                status = pc::Status::Ok;
            }
        } else
            status = runtime.command(line);
        dispatch_ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() -
                                                                dispatch_start)
                          .count();
        if (!render(status)) {finish();return 3;}
    }
    finish();
    return 0;
}
