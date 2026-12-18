#include "pc/runtime.hpp"
#include "pc/ui_draw.hpp"
#include <string>

extern void check(bool, const char *);

void run_phase34_theme_tests() {
    using namespace pc;
    auto theme=[](const Application &a){return a.json().find("\"theme\":\"dark\"")!=std::string::npos;};
    Runtime ui_runtime{true};
    auto &a=ui_runtime.application();
    Framebuffer f;
    check(f.allocate(854,480),"theme framebuffer allocated");
    ui_runtime.update(100);
    check(theme(a)&&ui_runtime.render(f)&&f.at(2,55)==ui::paper_color(true),"fresh firmware starts in dark mode");
    ui_runtime.command("settings");
    auto press=[&](int i) {
        ui_runtime.key({i-1,KeyType::Press,200});
        ui_runtime.key({i-1,KeyType::Release,201});
    };
    press(26); // Preserve the old Up shortcut to Exam Lock.
    press(26); // Appearance sits directly above Exam Lock.
    check(a.json().find("\"settings_selected\":16")!=std::string::npos,"Appearance accessible from Settings");
    press(27);
    check(!theme(a)&&ui_runtime.render(f)&&f.at(2,19)==ui::paper_color(false),"Settings immediately redraws in light mode");
    const auto saved=a.session();
    check(saved.rfind("SESSION 21 ",0)==0,"theme saved in v21 session");
    Application loaded{true};
    check(loaded.restore_session(saved)&&!theme(loaded),"light mode survives a session restore");
    std::string previous=saved;
    previous.replace(8,2,"20");
    check(previous.size()>3&&previous.substr(previous.size()-3)==" 0\n","legacy fixture has only new theme field to strip");
    previous.replace(previous.size()-3,3,"\n");
    check(loaded.restore_session(previous)&&theme(loaded),"legacy v20 sessions migrate to dark without losing data");
    auto bad=saved;
    bad[bad.size()-2]='9';
    check(!loaded.restore_session(bad)&&theme(loaded),"invalid theme value cannot modify session");
    check(a.command("theme dark")==Status::Ok && theme(a),"dark preference command switches palette only");
}

