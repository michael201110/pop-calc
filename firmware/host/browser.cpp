#include "sim_motor.hpp"
#include "pc/input.hpp"
#include <emscripten.h>
#include <sstream>
#include <algorithm>

namespace {
// Browser scheduling can pause for seconds. Advance the whole simulation,
// including its virtual motor, by the same bounded amount on each service.
uint64_t tick=0, scheduled_tick=0;
double last_browser_ms=0;
double simulated_seconds() { return double(tick)/1000.0; }
SimulatedCameraMotor motor(simulated_seconds);
pc::CameraMotionLimits limits() {
    pc::CameraMotionLimits value;
    value.service_gap_ms = 500;
    return value;
}
pc::FileSessionStore store("session");
pc::SessionJournal journal(store);
pc::Runtime app(true,&journal,false,&motor,nullptr,limits());
pc::Framebuffer screen;
pc::Keyboard keyboard;
std::array<bool,49> keys{};
bool side_high=true;
std::string state;

void service_time() {
    const double now=emscripten_get_now();
    const double elapsed=now-last_browser_ms;
    if (elapsed<1.0) return; // keep fractional milliseconds for the next call
    const auto whole=uint64_t(elapsed);
    last_browser_ms+=double(whole);
    scheduled_tick+=std::min<uint64_t>(whole,100);
    // Debounced synthetic key transitions can briefly lead the scheduler.
    tick=std::max(tick,scheduled_tick);
}

void scan() {
    keyboard.update(keys,tick);
    pc::KeyEvent event;
    while (keyboard.pop(event)) app.key(event);
}
void settle() {
    scan();
    tick+=pc::Keyboard::debounce_ms;
    scan();
}
}

extern "C" {
EMSCRIPTEN_KEEPALIVE void boot() {
    last_browser_ms=emscripten_get_now();
    screen.allocate(854,480);
    app.start();
    pc::Status status{};
    app.side_button_sample(true,0,status);
    app.begin_startup();
}
EMSCRIPTEN_KEEPALIVE const char *dispatch(const char *input) {
    const std::string line(input);
    service_time();
    // Stamp motion requests with this dispatch's time, not the prior poll.
    app.update(tick);
    scan();
    pc::Status side_status{};
    app.side_button_sample(side_high,tick,side_status);
    auto side = [&](bool high) {
        if (side_high==high) return;
        side_high=high;
        app.side_button_sample(high,++tick,side_status);
        tick+=pc::SideButton::debounce_ms;
        app.side_button_sample(high,tick,side_status);
    };
    if (line=="side tap") { side(false);side(true); }
    else if (line=="side down") side(false);
    else if (line=="side up") side(true); else if (line.rfind("down ",0)==0 || line.rfind("up ",0)==0 || line.rfind("tap ",0)==0) {
        std::istringstream in(line);
        std::string op;
        int n;
        if (in>>op>>n && n>=1 && n<=49) {
            keys[n-1]=op!="up";
            settle();
            if (op=="tap") {keys[n-1]=false; settle();}
        }
    } else if (!line.empty()) app.command(line);
    app.update(tick);
    app.work_once();
    app.storage_once();
    state=app.json();
    return state.c_str();
}
EMSCRIPTEN_KEEPALIVE int ui_motion_active() { return app.ui_motion_active() ? 1 : 0; }
EMSCRIPTEN_KEEPALIVE void set_ui_motion(int enabled) { app.set_ui_motion(enabled != 0); }
EMSCRIPTEN_KEEPALIVE const uint16_t *pixels() {
    return app.render(screen) ? screen.data() : nullptr;
}
}
