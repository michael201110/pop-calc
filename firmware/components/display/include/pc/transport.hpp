#pragma once
#include "pc/display.hpp"
namespace pc {
struct Region {
    int x=0,y=0,width=0,height=0;
    bool valid(int w,int h) const {
        return x>=0 && y>=0 && width>0 && height>0 && width<=w && height<=h && x<=w-width && y<=h-height;
    }
};
struct DisplayConfig {int width=800,height=480;unsigned tile_rows=8;};
// A transport must complete OR abort DMA before returning; it may never retain pixels.
// RGB565 is the memory format, not an assertion about a particular panel's wire format.
class PixelTransport {
  public:
    virtual ~PixelTransport()=default;
    virtual Status write(Region,const uint16_t *pixels,std::size_t count,unsigned timeout_ms)=0;
    virtual Status sleep(bool)=0;
    virtual Status brightness(unsigned)=0;
};
class HeadlessDisplay final:public Display {
    bool asleep_=false;
    uint64_t frames_=0,pixels_=0;
  public:
    Status present(const Framebuffer &f,int x,int y,int w,int h) override {
        Region r{x,y,w,h};if(!f.ready()||!r.valid(f.width(),f.height()))return Status::Invalid;
        if(asleep_)return Status::Blocked;
        ++frames_;pixels_+=uint64_t(w)*h;return Status::Ok;
    }
    Status sleep(bool value) override {asleep_=value;return Status::Ok;}
    Status brightness(unsigned value) override {return value>100?Status::Invalid:Status::Ok;}
    uint64_t frames() const {return frames_;}
    uint64_t pixels() const {return pixels_;}
};
// One bounded DMA-capable staging tile. The UI retains the full framebuffer.
class TransportDisplay final:public Display {
    PixelTransport &transport_;
    DisplayConfig config_;
    uint16_t *tile_=nullptr;
    uint64_t transfers_=0,pixels_=0;
  public:
    TransportDisplay(PixelTransport &transport,DisplayConfig config):transport_(transport),config_(config){}
    ~TransportDisplay() override;
    TransportDisplay(const TransportDisplay &)=delete;
    Status initialize(std::size_t budget=20480);
    Status present(const Framebuffer &,int,int,int,int) override;
    Status sleep(bool value) override {return transport_.sleep(value);}
    Status brightness(unsigned value) override {return value>100?Status::Invalid:transport_.brightness(value);}
    uint64_t transfers() const {return transfers_;}
    uint64_t pixels() const {return pixels_;}
    std::size_t staging_bytes() const {return tile_?std::size_t(config_.width)*config_.tile_rows*2:0;}
};
enum class DisplayPattern {Red,Green,Blue,Bars,Checker,Coordinates,Text,Math};
void display_pattern(Framebuffer &,DisplayPattern);
}
