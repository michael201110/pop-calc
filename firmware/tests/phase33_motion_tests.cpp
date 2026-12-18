#include "pc/runtime.hpp"

extern void check(bool,const char *);

void run_phase33_motion_tests() {
    using namespace pc;
    Framebuffer small;
    check(small.allocate(8,6),"motion band framebuffer");
    for(int y=0;y<6;++y)
        for(int x=0;x<8;++x) small.pixel(x,y,uint16_t(10*y+x));
    small.slide_band(1,5,2,1,0xffff);
    check(small.at(3,0)==3 && small.at(3,5)==53,"motion leaves pinned chrome");
    check(small.at(3,1)==0xffff && small.at(0,2)==0xffff &&
          small.at(3,2)==11,"motion moves RGB565 in place");
    small.slide_band(1,5,-2,-1,0);
    check(small.at(1,1)==11 && small.at(7,1)==0 && small.at(3,4)==0,
          "motion moves the reverse direction without stale pixels");

    Runtime app(true);
    Framebuffer frame;
    check(frame.allocate(427,240),"motion physical scaling framebuffer");
    app.update(1000);
    check(app.render(frame) && !app.ui_motion_active(),"motion first frame is instant");
    app.command("apps");
    app.update(1016);
    check(app.application().page()==Page::Apps && app.render(frame) && app.ui_motion_active(),
          "motion opens Home immediately and animates presentation");
    auto hash=[&](){
        uint64_t h=1469598103934665603ULL;
        for(int i=0;i<frame.width()*frame.height();++i) h=(h^frame.data()[i])*1099511628211ULL;
        return h;
    };
    auto initial=hash();
    check(!app.render(frame),"motion does not redraw the same timestamp");
    app.update(1080);
    check(app.render(frame) && hash()!=initial,"motion renders a distinct eased frame");
    app.command("home");
    app.update(1096);
    check(app.application().page()==Page::Home && app.render(frame),"motion accepts return input mid-animation");
    app.update(1400);
    check(app.render(frame) && !app.ui_motion_active(),"motion settles on the unshifted frame");
    auto settled=hash();
    check(app.render(frame,true) && hash()==settled,"motion leaves no shifted pixels at settle");
    app.update(1416);
    check(!app.render(frame),"motion does not redraw a settled screen");

    app.command("apps"); app.update(1432); app.render(frame);
    app.set_ui_motion(false); app.update(1448);
    check(app.render(frame) && !app.ui_motion_active(),"motion can be cancelled immediately");
    app.command("home"); app.update(1464);
    check(app.render(frame) && !app.ui_motion_active(),"reduced motion skips app entrance");
}

