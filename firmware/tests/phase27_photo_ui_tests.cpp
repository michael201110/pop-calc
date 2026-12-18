#include "pc/ui.hpp"
#include <array>
#include <memory>
#include <string>
extern void check(bool, const char *);
namespace {
void tap(pc::Application &app, int reference) {
    app.key({reference - 1, pc::KeyType::Press, 0, false, false});
    app.key({reference - 1, pc::KeyType::Release, 1, false, false});
}
}
void run_phase27_photo_ui_tests() {
    using namespace pc;
    const std::array<Page, 28> pages{{Page::Home, Page::Statistics, Page::Distribution,
        Page::Spreadsheet, Page::Graph, Page::Dyna, Page::Conic, Page::Graph3D,
        Page::Recursion, Page::Equations, Page::NumIneq, Page::Python, Page::BaseN,
        Page::Financial, Page::Geometry, Page::Database, Page::ProbSim, Page::ECon5,
        Page::Variables, Page::Diagnostics, Page::ExamMode, Page::History, Page::Functions,
        Page::Matrices, Page::Settings, Page::Keyboard, Page::Camera, Page::Photos}};
    constexpr int shortcut[] = {40,41,42,35,36,37,30,31,32,13,14,15,16,17,18,19,20,21,22,23,24,30,31,32,35,36,37,38};
    for (std::size_t i = 0; i < pages.size(); ++i) {
        auto direct = std::make_unique<Application>(true);
        tap(*direct,1);
        if (i>=9) tap(*direct,9);
        tap(*direct,shortcut[i]);
        check(direct->page()==pages[i], "Every launcher badge opens the matching app");
        auto app = std::make_unique<Application>(true);
        app->command("apps");
        for (std::size_t page = 0; page < i/12; ++page) tap(*app, 7);
        for (std::size_t key = 0; key < i%12; ++key) tap(*app, 29);
        tap(*app, 27);
        check(app->page() == pages[i], "International order and extra tools reachable from keypad");
    }
    auto app = std::make_unique<Application>(true);
    app->command("apps");tap(*app, 6);tap(*app, 25);tap(*app, 27);
    check(app->page() == Page::Photos, "Last page wraps to Photos");
    tap(*app, 27);tap(*app, 5);
    check(app->take_job().empty(), "empty Photos cannot verify or delete an invented file");
    tap(*app, 34);
    check(app->take_job() == "photo list", "Photos AC queues actual repository refresh");
    check(app->json().find("\"photos\":[]") != std::string::npos &&
          app->json().find("\"photo_status\":\"UNAVAILABLE\"") != std::string::npos,
          "Photos state starts empty and explicitly unavailable");
    tap(*app, 1);
    check(app->page() == Page::Apps, "Photos HOME opens launcher");
    tap(*app, 40);
    check(app->page() == Page::Home, "Shortcut 1 opens Calculate");

    app->command("camera");tap(*app, 27);
    check(app->take_job() == "camera extend", "camera selection queues extend without inventing hardware success");
    tap(*app, 28);tap(*app, 27);
    check(app->take_job() == "camera retract", "camera second selection requests retract");
    tap(*app, 28);tap(*app, 27);
    check(app->take_job() == "camera stop", "camera stop remains a distinct explicit request");
    tap(*app, 28);tap(*app, 27);
    check(app->take_job() == "camera capture", "capture delegates to Runtime for explicit unavailable hardware result");
    tap(*app, 34);
    check(app->take_job() == "camera stop", "camera AC requests stop rather than sampling or capture");
    tap(*app, 28);
    check(app->json().find("\"camera_selected\":0") != std::string::npos,
          "camera menu wraps through exactly four operations");
    tap(*app, 8);tap(*app, 1);
    check(app->page() == Page::Apps, "camera physical SHIFT HOME returns to Apps");

    auto restricted = std::make_unique<Application>(false);
    restricted->command("photos");tap(*restricted, 34);tap(*restricted, 27);tap(*restricted, 5);
    check(restricted->take_job().empty(), "restricted Photos cannot queue storage read or delete");
    auto state = restricted->json();
    check(state.find("\"photo_count\":0") != std::string::npos &&
          state.find("\"photos\":[]") != std::string::npos &&
          state.find("\"photo_status\":\"BLOCKED\"") != std::string::npos,
          "restricted JSON provides no photo identities, capacity or catalog");
    restricted->command("camera");tap(*restricted, 27);tap(*restricted, 34);
    check(restricted->take_job().empty() && restricted->json().find("\"camera_status\":\"BLOCKED\"") != std::string::npos,
          "restricted camera UI blocks motion and capture requests");
    tap(*restricted, 1);
    check(restricted->page() == Page::Apps, "restricted media page retains safe HOME navigation");

    for (auto dimensions : {std::array<int, 2>{800, 480}, {1024, 600}, {1280, 720}}) {
        Framebuffer frame;
        check(frame.allocate(dimensions[0], dimensions[1], std::size_t(dimensions[0]) * dimensions[1] * 2),
              "media page test framebuffer allocates at each supported resolution");
        app->command("apps");tap(*app, 6);tap(*app, 25); // Last or preceding media entry remains in the scrolling window.
        app->render(frame);
        check(frame.at(0, dimensions[1] - 1) != 0,
              "scrolling Apps render retains footer within framebuffer at each resolution");
        app->command("photos");app->render(frame);
        app->command("camera");app->render(frame);
        restricted->command("photos");restricted->render(frame);
    }
}
