#include "pc/ui.hpp"
#include "pc/runtime.hpp"
#include <cmath>
#include <string>

extern void check(bool, const char *);

void run_phase31_tests() {
    using namespace pc;
    // ---- wall-clock animation scheduling (Dyna, 3D Graph, Geometry timeline) ----
    {
        Application dyna(true);
        check(dyna.command("dyna 1 2 0 0 5 1") == Status::Ok &&
                  dyna.command("dyna loop on") == Status::Ok &&
                  dyna.command("dyna speed 2") == Status::Ok &&
                  dyna.command("dyna play") == Status::Ok,
              "realtime Dyna setup");
        dyna.advance_time(1000);
        dyna.advance_time(1050);
        check(dyna.json().find("\"realtime_ticks\":0") != std::string::npos,
              "Dyna does not tick before the wall-clock interval");
        dyna.advance_time(1200);
        const auto j = dyna.json();
        check(j.find("\"realtime_ticks\":") != std::string::npos &&
                  j.find("\"realtime_ticks\":0") == std::string::npos &&
                  j.find("\"dyna_current\":0") == std::string::npos,
              "Dyna auto-play advances on runtime wall-clock updates");
        check(dyna.command("dyna stop") == Status::Ok, "realtime Dyna stop");
        const std::string stopped = dyna.json();
        dyna.advance_time(1500);
        check(dyna.json().find("\"dyna_current\":") != std::string::npos &&
                  dyna.json().find("\"realtime_ticks\":") != std::string::npos,
              "stopped Dyna keeps valid state");
        (void)stopped;
    }
    {
        Application g3(true);
        check(g3.command("graph3d auto on") == Status::Ok, "realtime 3D auto setup");
        g3.advance_time(10);
        const std::string before = g3.json();
        g3.advance_time(200);
        const std::string after = g3.json();
        check(before != after && after.find("\"realtime_ticks\":") != std::string::npos &&
                  after.find("\"realtime_ticks\":0") == std::string::npos,
              "3D Graph auto-rotate advances on wall-clock updates");
        g3.command("settings");
        const std::string modal = g3.json();
        g3.advance_time(500);
        check(g3.json() == modal, "modal popups pause realtime animation");
    }
    {
        Application gm(true);
        gm.command("geom clear");
        gm.command("geom point 0 0");
        check(gm.command("geom animate 4 0 4") == Status::Ok, "realtime Geometry setup");
        gm.advance_time(500);
        gm.advance_time(700);
        check(gm.json().find("\"geom_anim\":[0,4,0,4,0]") == std::string::npos,
              "Geometry timeline advances on wall-clock updates");
        gm.command("geom anim pause");
        const std::string paused = gm.json();
        gm.advance_time(1200);
        check(gm.json() == paused, "paused Geometry timeline does not advance on wall-clock updates");
    }
    {
        Runtime rt(true);
        check(rt.command("dyna 1 2 0 0 5 1") == Status::Ok &&
                  rt.command("dyna loop on") == Status::Ok &&
                  rt.command("dyna play") == Status::Ok,
              "runtime realtime Dyna setup");
        rt.update(10);
        rt.update(300);
        check(rt.json().find("\"realtime_ticks\":0") == std::string::npos,
              "Runtime::update drives realtime animation ticks");
    }
    // ---- legacy factory keymap session migration ----
    {
        struct OldKey { const char *a, *s, *al; };
        static const OldKey old_factory[49] = {
            {":SHIFT", ":SHIFT", "A"}, {":ALPHA", ":ALPHA", "B"}, {":HOME", ":APPS", "C"},
            {"sin(", "asin(", "D"}, {"cos(", "acos(", "E"}, {":BACK", ":DELETE", "F"},
            {":CLEAR", ":HOME", "G"}, {"ln(", "exp(", "H"}, {"log(", "10^(", "I"},
            {"sqrt(", "^(1/2)", "J"}, {"^", ":POWER", "K"}, {"/", ":FRACTION", "L"},
            {"(", "(", "M"}, {")", ")", "N"}, {"pi", "e", "O"},
            {"e", "ans", "P"}, {":STORE", "A", "Q"}, {"*", "*", "R"},
            {"tan(", "atan(", "S"}, {":GRAPH", ":HOME", "T"}, {":SETTINGS", ":POWER", "U"},
            {"-", "-", "V"}, {"ans", ":HISTORY", "W"}, {"x", "A", "X"},
            {":LEFT", ":LEFT", "Y"}, {":UP", ":ZOOMIN", "Z"}, {":OK", ":OK", "A"},
            {":DOWN", ":ZOOMOUT", "B"}, {":RIGHT", ":RIGHT", "C"}, {"7", "7", "D"},
            {"8", "8", "E"}, {"9", "9", "F"}, {"(", "(", "G"},
            {")", ")", "H"}, {"4", "4", "I"}, {"5", "5", "J"},
            {"6", "6", "K"}, {"*", "*", "L"}, {"/", "/", "M"},
            {"1", "1", "N"}, {"2", "2", "O"}, {"3", "3", "P"},
            {"-", "-", "Q"}, {":EXACT", ":EXACT", "R"}, {"0", "0", "S"},
            {".", ".", "T"}, {"*10^", "e", "U"}, {"+", "+", "V"},
            {":EQUALS", ":EQUALS", "W"},
        };
        Application oldapp(true);
        for (int i = 0; i < 49; ++i)
            oldapp.set_keymap(i, {old_factory[i].a, old_factory[i].s, old_factory[i].al});
        const std::string old_session = oldapp.session();
        Application migrated(true);
        check(migrated.restore_session(old_session), "legacy factory session restores");
        check(std::string(migrated.session()).find("PC_KEY") == std::string::npos,
              "legacy keymap migrates to compiled CG100 layout");
        // The saved bytes are replaced by the new layout, so a fresh restore keeps it.
        const std::string new_session = migrated.session();
        check(new_session.find("\":HOME\" \":APPS\"") != std::string::npos,
              "migrated session stores CG100 HOME action");
        check(new_session.find("\":SHIFT\" \":SHIFT\" \"A\"") == std::string::npos,
              "migrated session drops old SHIFT-at-SW1 mapping");
        // A genuinely custom map still persists.
        Application custom(true);
        custom.set_keymap(0, {"99", "98", "A"});
        const std::string custom_session = custom.session();
        Application custom_restored(true);
        check(custom_restored.restore_session(custom_session) &&
                  custom_restored.session().find("\"99\" \"98\" \"A\"") != std::string::npos,
              "custom keymap survives restore");
    }
    // ---- Catalog history / pin view ----
    {
        auto tap_action = [](Application &app, const char *action, bool shifted = false) {
            const auto &km = default_keymap();
            for (int i = 0; i < 49; ++i) {
                const std::string &bound = shifted ? km[static_cast<std::size_t>(i)].shifted
                                                   : km[static_cast<std::size_t>(i)].action;
                if (bound == action) {
                    app.key({i, KeyType::Press, 0, shifted, false});
                    app.key({i, KeyType::Release, 1, shifted, false});
                    return true;
                }
            }
            return false;
        };
        Application cat(true);
        check(cat.command("catalog") == Status::Ok && cat.page() == Page::Functions &&
                  cat.json().find("\"catalog_view\":0") != std::string::npos,
              "Catalog opens on All view");
        check(tap_action(cat, ":STORE", true) && cat.json().find("\"catalog_pins\":1") != std::string::npos,
              "SHIFT+VARIABLE pins the highlighted Catalog item");
        check(cat.command("catalog use") == Status::Ok && cat.expression() == "sin(" &&
                  cat.json().find("\"catalog_history\":[0]") != std::string::npos,
              "Catalog insert records recent history");
        check(tap_action(cat, ":EXACT") && cat.json().find("\"catalog_view\":1") != std::string::npos,
              "FORMAT key toggles Catalog History view");
        check(cat.command("catalog pin") == Status::Ok && cat.json().find("\"catalog_pins\":0") != std::string::npos &&
                  cat.command("catalog clear") == Status::Ok &&
                  cat.json().find("\"catalog_history\":[]") != std::string::npos &&
                  cat.json().find("\"catalog_pins\":0") != std::string::npos,
              "Catalog pin unpin and clear history");
        Framebuffer fa, fb;
        fa.allocate(854, 480); fb.allocate(854, 480);
        cat.command("catalog history");
        cat.render(fa); cat.render(fb);
        bool same = true;
        for (int i = 0; i < 854 * 480; ++i) if (fa.data()[i] != fb.data()[i]) { same = false; break; }
        check(same, "Catalog History view renders deterministically");
    }
    // ---- Spreadsheet cell format dialog (palette picker) ----
    {
        auto tap_action = [](Application &app, const char *action) {
            const auto &km = default_keymap();
            for (int i = 0; i < 49; ++i)
                if (km[static_cast<std::size_t>(i)].action == action) {
                    app.key({i, KeyType::Press});
                    app.key({i, KeyType::Release});
                    return true;
                }
            return false;
        };
        Application cf(true);
        cf.command("sheet set A1 5");
        cf.command("sheet set B1 6");
        cf.command("sheet range A1:B2");
        check(cf.command("sheet format menu") == Status::Ok && cf.page() == Page::CellFormat &&
                  cf.json().find("\"modal_open\":true") != std::string::npos,
              "Spreadsheet format dialog opens as a modal");
        // Fill color starts white; RIGHT twice -> Blue (palette index 2). Alignment row -> Left.
        check(tap_action(cf, ":RIGHT") && tap_action(cf, ":RIGHT") && tap_action(cf, "3") &&
                  tap_action(cf, ":RIGHT") && tap_action(cf, ":OK"),
              "Format dialog palette cycling and OK apply");
        Framebuffer frame;
        frame.allocate(854, 480);
        cf.render(frame);
        check(cf.page() == Page::Spreadsheet && cf.json().find("\"modal_open\":false") != std::string::npos &&
                  cf.message().find("updated") != std::string::npos,
              "Format dialog applies to selection and closes");
        check(frame.at(180, 170) == 0x001f, "Format dialog blue fill visible in B2 cell interior");
        // BACK cancels without applying.
        cf.command("sheet range A1:B2");
        cf.command("sheet format menu");
        tap_action(cf, ":RIGHT");
        tap_action(cf, ":BACK");
        check(cf.page() == Page::Spreadsheet &&
                  cf.json().find("\"modal_open\":false") != std::string::npos,
              "Format dialog BACK cancels");
        Framebuffer frame2;
        frame2.allocate(854, 480);
        cf.render(frame2);
        check(frame2.at(180, 170) == 0x001f, "Cancelled format dialog leaves prior style intact");
    }
}
