#include "pc/runtime.hpp"
#include "pc/math_layout.hpp"
#include "pc/transport.hpp"
#include "allocation.hpp"
#include <algorithm>
#include <chrono>
#include <functional>
#include <iostream>
#include <vector>
namespace {
class CopyTransport final:public pc::PixelTransport {
    std::vector<uint16_t> pixels_=std::vector<uint16_t>(800*480);
  public:
    pc::Status write(pc::Region r,const uint16_t *p,std::size_t,unsigned) override {
        for(int y=0;y<r.height;++y)std::copy_n(p+y*r.width,r.width,pixels_.data()+(r.y+y)*800+r.x);
        return pc::Status::Ok;
    }
    pc::Status sleep(bool) override {return pc::Status::Ok;}
    pc::Status brightness(unsigned) override {return pc::Status::Ok;}
};
bool first=true;
void measure(const char *name,const std::function<void()> &work) {
    for(int i=0;i<3;++i)work();std::vector<double> samples;
    for(int i=0;i<30;++i) {auto start=std::chrono::steady_clock::now();work();samples.push_back(std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-start).count());}
    std::sort(samples.begin(),samples.end());
    if(!first)std::cout<<',';first=false;
    std::cout<<"{\"workload\":\""<<name<<"\",\"samples\":30,\"min_us\":"<<samples.front()<<",\"median_us\":"<<(samples[14]+samples[15])/2<<",\"p95_us\":"<<samples[28]<<",\"max_us\":"<<samples.back()<<'}';
}
}
int main() {
    pc::Framebuffer frame;if(!frame.allocate(800,480))return 2;
    pc::Application app(true);app.command("calc (1+2)/(3+4)");
    pc::Runtime runtime(true);runtime.render(frame);
    pc::Expression expression;expression.parse("(x^2+1)/(sqrt(x+2))");pc::MathLayout layout(expression);
    CopyTransport transport;pc::TransportDisplay display(transport,{800,480,8});if(display.initialize()!=pc::Status::Ok)return 3;
    pc::GraphData samples;pc::Calculator calculator;pc::Viewport viewport;pc::Environment environment;
    bool toggle=false;
    std::cout<<"{\"scope\":\"native Windows CPU, no display transfer or hardware timing\",\"warmups\":3,\"records\":[";
    measure("full calculator raster",[&]{app.render(frame);});
    measure("clipped calculator raster",[&]{runtime.command(toggle?"expr 123+456":"expr 456+123");toggle=!toggle;runtime.render(frame);});
    measure("idle runtime update",[&]{runtime.render(frame);});
    measure("math layout measure and draw",[&]{auto box=layout.measure();layout.draw(frame,20,40+box.ascent,2,0xffff);});
    measure("bitmap text 100 labels",[&]{for(int i=0;i<100;++i)frame.text(10,10,"pop!calc scientific",0xffff,2,false);});
    for(const char *function:{"x^2","sin(x)","1/x","tan(x)","sin(x)/x"})measure(function,[&]{pc::sample_graph_into(samples,calculator,function,environment,viewport);});
    app.command("graph sin(x)/x");app.render(frame);
    measure("cached graph full raster",[&]{app.render(frame);});
    measure("mock full staging copy",[&]{display.present(frame,0,0,800,480);});
    measure("mock 64x64 staging copy",[&]{display.present(frame,20,30,64,64);});
    // Original RGB565 fixture; CPU drawing only, no JPEG or frame-file writes.
    std::vector<uint16_t> image(320*240);
    for(std::size_t i=0;i<image.size();++i)image[i]=uint16_t(i*17);
    auto legacy_photo=[&] {
        for(int row=0;row<240;++row)for(int column=0;column<320;++column)
            frame.rect(208+column*384/320,92+row*288/240,
                       (column+1)*384/320-column*384/320,
                       (row+1)*288/240-row*288/240,image[row*320+column]);
    };
    legacy_photo();
    std::vector<uint16_t> expected(frame.data(),frame.data()+800*480);
    if(!frame.blit_rgb565(image.data(),image.size(),320,240,208,92,384,288) ||
       !std::equal(expected.begin(),expected.end(),frame.data()))return 4;
    measure("legacy per-cell photo raster",legacy_photo);
    measure("bounded photo blit",[&]{frame.blit_rgb565(image.data(),image.size(),320,240,208,92,384,288);});
    std::cout<<"],\"framebuffer_bytes\":768000,\"staging_bytes\":"<<display.staging_bytes()<<",\"cpp_new_peak_requested_bytes\":"<<pc_allocation_peak()<<",\"cpp_new_live_bytes\":"<<pc_allocation_live()<<"}\n";
}
