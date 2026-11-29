#include "pc/ui.hpp"
#include <algorithm>
#include <array>
#include <memory>
#include <limits>
#include <string>
extern void check(bool, const char *);
namespace {
void tap(pc::Application &app, int reference) {
    app.key({reference - 1, pc::KeyType::Press});
    app.key({reference - 1, pc::KeyType::Release});
}
bool preview_visible(const pc::Application &app) {
    return app.json().find("\"photo_preview_visible\":true") != std::string::npos;
}
std::shared_ptr<pc::JpegPreview> renderer_fixture() {
    // Deliberately synthetic RGB565 pixels test rendering only. They are not
    // sensor data, a JPEG decoding result, or evidence of a physical camera.
    auto image = std::make_shared<pc::JpegPreview>();
    image->pixels = std::make_unique<uint16_t[]>(4);
    image->width = image->height = 2;
    image->source_width = image->source_height = 4;
    image->pixel_count = 4;
    image->pixels[0] = 0xf800; image->pixels[1] = 0x07e0;
    image->pixels[2] = 0x001f; image->pixels[3] = 0xffff;
    return image;
}
}
void run_phase27_image_ui_tests() {
    using namespace pc;
    auto image = renderer_fixture();
    auto app = std::make_unique<Application>(true);
    check(!app->set_photo_preview(image, 7), "preview publication requires the Photos page");
    app->command("photos");
    check(!app->set_photo_preview(image, 0) && !app->set_photo_preview({}, 7),
          "preview publication rejects missing identity and buffer");
    auto invalid = renderer_fixture();
    invalid->pixel_count = 3;
    check(!app->set_photo_preview(invalid, 7), "preview publication rejects inconsistent pixel count");
    invalid->pixel_count = 4; invalid->width = 321;
    check(!app->set_photo_preview(invalid, 7), "preview publication enforces bounded dimensions");
    invalid->width = 2; invalid->source_width = 8193;
    check(!app->set_photo_preview(invalid, 7), "preview publication enforces bounded source metadata");
    invalid->source_width = 8192; invalid->source_height = 8192;
    check(!app->set_photo_preview(invalid, 7), "preview publication enforces source pixel limit");
    check(app->set_photo_preview(image, 7) && preview_visible(*app),
          "valid renderer fixture publishes immutable bounded preview");
    const auto state = app->json();
    check(state.find("\"photo_preview_id\":7") != std::string::npos &&
          state.find("\"photo_preview_width\":2") != std::string::npos &&
          state.find("\"photo_preview_height\":2") != std::string::npos &&
          state.find("pixels") == std::string::npos && state.find("base64") == std::string::npos,
          "preview diagnostics expose identity and dimensions without image bytes");
    check(!app->set_photo_preview(invalid, 8) && app->json().find("\"photo_preview_id\":7") != std::string::npos,
          "invalid replacement preserves the existing valid preview");
    {
        auto copy = std::make_unique<Application>(*app);
        check(image.use_count() == 3 && preview_visible(*copy),
              "application snapshots share immutable preview pixels instead of copying buffers");
    }
    for (auto dimensions : {std::array<int, 2>{800, 480}, {1024, 600}, {1280, 720}}) {
        Framebuffer frame, clipped;
        const auto pixels = std::size_t(dimensions[0]) * dimensions[1];
        check(frame.allocate(dimensions[0], dimensions[1], pixels * 2) &&
              clipped.allocate(dimensions[0], dimensions[1], pixels * 2),
              "preview renderer fixture allocates exact supported resolution budgets");
        app->render(frame);
        auto at = [&](int x, int y) {
            return frame.at(int(int64_t(x) * dimensions[0] / 800),
                            int(int64_t(y) * dimensions[1] / 480));
        };
        check(at(300, 140) == 0xf800 && at(500, 140) == 0x07e0 &&
              at(300, 300) == 0x001f && at(500, 300) == 0xffff,
              "RGB565 renderer preserves synthetic quadrant colors at every supported resolution");
        int image_left = dimensions[0], image_right = -1;
        const int test_row = 150 * dimensions[1] / 480;
        for (int x = 24 * dimensions[0] / 800; x < 776 * dimensions[0] / 800; ++x)
            if (frame.at(x, test_row)) {image_left = std::min(image_left, x);image_right = x;}
        const int physical_height = 380 * dimensions[1] / 480 - 92 * dimensions[1] / 480;
        const int physical_width = image_right - image_left + 1;
        const int difference = physical_width - physical_height;
        check(difference >= -2 && difference <= 2 && at(30, 150) == 0 && at(770, 150) == 0,
              "square preview remains physically square within two pixel rounding at every resolution");
        clipped.logical_size(800, 480); clipped.clear(0x5294);
        clipped.clip(24, 92, 376, 288); app->render(clipped);
        const int left = 24 * dimensions[0] / 800, right = 400 * dimensions[0] / 800;
        const int top = 92 * dimensions[1] / 480, bottom = 380 * dimensions[1] / 480;
        bool matches = true;
        for (int y = 0; y < dimensions[1]; ++y) for (int x = 0; x < dimensions[0]; ++x) {
            const bool inside = x >= left && x < right && y >= top && y < bottom;
            if (clipped.at(x, y) != (inside ? frame.at(x, y) : uint16_t(0x5294))) matches = false;
        }
        check(matches, "clipped image redraw matches full reference inside region and preserves every outside pixel");

        std::array<uint16_t,35> pattern{};
        for (std::size_t i=0;i<pattern.size();++i) pattern[i]=uint16_t(i*1877);
        for (auto destination : {std::array<int,4>{17,81,433,197}, {-35,80,85,41}, {22,90,3,2}}) {
            frame.reset_clip();clipped.reset_clip();frame.clear(0x5294);clipped.clear(0x5294);
            frame.clip(24,92,376,288);clipped.clip(24,92,376,288);
            const auto x=destination[0],y=destination[1],w=destination[2],h=destination[3];
            const bool drawn=frame.blit_rgb565(pattern.data(),pattern.size(),7,5,x,y,w,h);
            // Retain the former per-cell rectangle path as an independent
            // raster oracle, including clipped and collapsed source cells.
            for (int row=0;row<5;++row) for (int column=0;column<7;++column) {
                const int x0=column*w/7,x1=(column+1)*w/7;
                const int y0=row*h/5,y1=(row+1)*h/5;
                clipped.rect(x+x0,y+y0,x1-x0,y1-y0,pattern[row*7+column]);
            }
            check(drawn && std::equal(frame.data(),frame.data()+pixels,clipped.data()),
                  "bounded RGB565 blit equals the former rectangle renderer byte for byte at all resolutions and clip cases");
        }
        frame.reset_clip();frame.clear(0x5294);
        check(!frame.blit_rgb565(nullptr,35,7,5,0,0,20,20) &&
              !frame.blit_rgb565(pattern.data(),34,7,5,0,0,20,20) &&
              !frame.blit_rgb565(pattern.data(),35,321,1,0,0,20,20) &&
              !frame.blit_rgb565(pattern.data(),35,7,5,0,0,0,20) &&
              frame.blit_rgb565(pattern.data(),35,7,5,std::numeric_limits<int>::max(),0,20,20) &&
              std::all_of(frame.data(),frame.data()+pixels,[](uint16_t v){return v==0x5294;}),
              "invalid bounded blits and fully offscreen extreme coordinates preserve every framebuffer pixel");
    }
    {
        Framebuffer fast,reference;fast.allocate(800,480);reference.allocate(800,480);
        auto full=std::make_unique<uint16_t[]>(320*240);
        for (int i=0;i<320*240;++i)full[i]=uint16_t(i*17);
        const bool drawn=fast.blit_rgb565(full.get(),320*240,320,240,208,92,384,288);
        for (int row=0;row<240;++row)for (int column=0;column<320;++column)
            reference.rect(208+column*384/320,92+row*288/240,
                           (column+1)*384/320-column*384/320,
                           (row+1)*288/240-row*288/240,full[row*320+column]);
        check(drawn && std::equal(fast.data(),fast.data()+800*480,reference.data()),
              "maximum320x240 preview blit matches complete legacy raster without an image-sized temporary buffer");
    }
    tap(*app, 6);
    check(!preview_visible(*app) && app->take_job().empty() &&
          app->json().find("\"photo_delete_pending\":false") != std::string::npos,
          "physical BACK closes image without initiating deletion");
    app->set_photo_preview(image, 7); tap(*app, 44);
    check(!preview_visible(*app) && app->take_job().empty(), "physical EXACT returns from image to catalog");
    app->set_photo_preview(image, 7); tap(*app, 27);
    check(preview_visible(*app) && app->take_job().empty(), "image equals does not silently delete or launch another operation");
    tap(*app, 28);
    check(!preview_visible(*app) && app->take_job().empty(), "image DOWN closes preview for catalog selection without implicit loading");
    app->set_photo_preview(image, 7); tap(*app, 7);
    check(!preview_visible(*app) && app->take_job() == "photo list", "idle image AC closes image and requests catalog refresh");
    app->set_photo_preview(image, 7); tap(*app, 3);
    check(app->page() == Page::Home && !preview_visible(*app) && image.use_count() == 1,
          "physical HOME releases preview memory and returns to calculation");
    app->command("photos"); app->set_photo_preview(image, 7); tap(*app, 1); tap(*app, 3);
    check(app->page() == Page::Apps && image.use_count() == 1, "physical SHIFT HOME releases image before Apps navigation");
    app->command("photos"); app->set_photo_preview(image, 7); app->set_page(Page::Graph);
    check(image.use_count() == 1 && !preview_visible(*app), "explicit page change releases the retained image");
    app->command("photos"); app->set_photo_preview(image, 7); app->command("exam");
    check(image.use_count() == 1 && !preview_visible(*app) &&
          app->json().find("\"photo_preview_id\":0") != std::string::npos &&
          !app->set_photo_preview(image, 7), "restricted mode releases image memory, redacts metadata and refuses publication");
}
