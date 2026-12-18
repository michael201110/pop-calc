#include "pc/runtime.hpp"
#include "pc/ui_draw.hpp"
#include <string>

extern void check(bool, const char *);

void run_phase34_theme_tests() {
    using namespace pc;
    for (const auto face : {ui::Caption,ui::Body,ui::Heading,ui::DisplayFace}) {
        const int width=ui::measure("0",face);
        for (const char digit : std::string_view("123456789"))
            check(ui::measure(std::string_view(&digit,1),face)==width,
                  "proportional interface font keeps tabular digits");
        for (const char *symbol : {"\xcf\x80","\xe2\x88\x9a","\xe2\x88\x92","\xc3\x97","\xc3\xb7","\xe2\x80\xa6"})
            check(ui::measure(symbol,face)>0,"math and ellipsis glyphs have a real advance");
    }
    Framebuffer gradient;
    check(gradient.allocate(80,60),"gradient framebuffer allocated");
    gradient.logical_size(40,30);
    gradient.clear(ui::kMagenta);
    gradient.clip(9,4,21,24);
    ui::gradient_card(gradient,5,4,30,24,6,0x0000,0x0861);
    check(gradient.at(36,8)==0x0000 && gradient.at(36,55)==0x0861,
          "gradient reaches exact endpoint colors at scaled resolution");
    check(gradient.at(17,30)==ui::kMagenta && gradient.at(60,30)==ui::kMagenta,
          "gradient respects logical clip on both sides");
    check(gradient.at(30,30)!=gradient.at(31,30) ||
          gradient.at(31,30)!=gradient.at(32,30) ||
          gradient.at(32,30)!=gradient.at(33,30),"native ordered dither mixes nearby tones");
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

