#include "pc/transport.hpp"
#include <algorithm>
#include <new>
#include <chrono>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif
namespace pc {
TransportDisplay::~TransportDisplay() {
#ifdef ESP_PLATFORM
    heap_caps_free(tile_);
#else
    if(tile_)::operator delete[](tile_,std::align_val_t(64));
#endif
}
Status TransportDisplay::initialize(std::size_t budget) {
    if(tile_)return Status::Blocked;
    if(config_.width<1||config_.width>1280||config_.height<1||config_.height>720||config_.tile_rows<1||config_.tile_rows>16)return Status::Invalid;
    auto bytes=std::size_t(config_.width)*config_.tile_rows*2;
    if(bytes>budget)return Status::Unavailable;
#ifdef ESP_PLATFORM
    tile_=static_cast<uint16_t *>(heap_caps_aligned_alloc(64,bytes,MALLOC_CAP_DMA|MALLOC_CAP_INTERNAL));
#else
    tile_=static_cast<uint16_t *>(::operator new[](bytes,std::align_val_t(64),std::nothrow));
#endif
    return tile_?Status::Ok:Status::Unavailable;
}
Status TransportDisplay::present(const Framebuffer &f,int x,int y,int w,int h) {
    Region region{x,y,w,h};
    if(!tile_)return Status::Unavailable;
    if(!f.ready()||f.width()!=config_.width||f.height()!=config_.height||!region.valid(f.width(),f.height()))return Status::Invalid;
    auto start=std::chrono::steady_clock::now();
    for(int top=y;top<y+h;top+=int(config_.tile_rows)) {
        int rows=std::min<int>(config_.tile_rows,y+h-top);
        for(int row=0;row<rows;++row)std::copy_n(f.data()+std::size_t(top+row)*f.width()+x,w,tile_+std::size_t(row)*w);
        auto spent=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-start).count();
        if(spent>=100)return Status::Unavailable;
        auto status=transport_.write({x,top,w,rows},tile_,std::size_t(w)*rows,unsigned(100-spent));
        if(status!=Status::Ok)return status;
        ++transfers_;pixels_+=uint64_t(w)*rows;
    }
    return Status::Ok;
}
void display_pattern(Framebuffer &f,DisplayPattern pattern) {
    if(!f.ready())return;
    f.reset_clip();f.logical_size(f.width(),f.height());
    auto w=f.width(),h=f.height();f.clear(0);
    if(pattern==DisplayPattern::Red||pattern==DisplayPattern::Green||pattern==DisplayPattern::Blue) {
        f.clear(pattern==DisplayPattern::Red?0xf800:pattern==DisplayPattern::Green?0x07e0:0x001f);return;
    }
    if(pattern==DisplayPattern::Bars) {
        constexpr uint16_t colors[]={0xffff,0xffe0,0x07ff,0x07e0,0xf81f,0xf800,0x001f,0};
        for(int i=0;i<8;++i) {f.rect(i*w/8,0,(i+1)*w/8-i*w/8,h,colors[i]);}
        return;
    }
    if(pattern==DisplayPattern::Checker) {
        for(int y=0;y<h;y+=16) {for(int x=0;x<w;x+=16)f.rect(x,y,16,16,((x/16+y/16)&1)?0xffff:0);}
        return;
    }
    if(pattern==DisplayPattern::Coordinates) {
        for(int y=0;y<h;y+=40)f.line(0,y,w-1,y,0x07e0);
        for(int x=0;x<w;x+=40)f.line(x,0,x,h-1,0xf800);
        f.text(5,5,"0,0",0xffff,2);f.rect(w-4,h-4,4,4,0xffff);return;
    }
    f.text(20,20,pattern==DisplayPattern::Text?"pop!calc DISPLAY TEXT / RGB565":"MATHEMATICAL GLYPHS",0xffff,2);
    if(pattern==DisplayPattern::Math) {
        f.text(50,100,"x^2 + 1",0xffff,3);f.line(40,135,250,135,0xffff);f.text(75,155,"x + 1",0xffff,3);
        f.text(300,110,"sqrt(2) / pi",0x07ff,3);
    }
}
}
