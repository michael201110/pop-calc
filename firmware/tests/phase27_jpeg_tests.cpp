#include "pc/jpeg_preview.hpp"
#include <algorithm>
#include <atomic>
#include <chrono>
#include <string>
#include <thread>
extern void check(bool,const char *);
std::string phase27_test_jpeg();
namespace {
// Original test images, encoded by Pillow; decoded reference samples use its independent libjpeg decoder.
std::string solid_jpeg() {
    static constexpr unsigned char bytes[]={
        255,216,255,224,0,16,74,70,73,70,0,1,1,0,0,1,0,1,0,0,255,219,0,67,0,3,2,2,3,2,2,3,
        3,3,3,4,3,3,4,5,8,5,5,4,4,5,10,7,7,6,8,12,10,12,12,11,10,11,11,13,14,18,16,13,
        14,17,14,11,11,16,22,16,17,19,20,21,21,21,12,15,23,24,22,20,24,18,20,21,20,255,219,0,67,1,3,4,
        4,5,4,5,9,5,5,9,20,13,11,13,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,
        20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,255,192,
        0,17,8,0,128,0,128,3,1,34,0,2,17,1,3,17,1,255,196,0,31,0,0,1,5,1,1,1,1,1,1,0,
        0,0,0,0,0,0,0,1,2,3,4,5,6,7,8,9,10,11,255,196,0,181,16,0,2,1,3,3,2,4,3,5,
        5,4,4,0,0,1,125,1,2,3,0,4,17,5,18,33,49,65,6,19,81,97,7,34,113,20,50,129,145,161,8,35,
        66,177,193,21,82,209,240,36,51,98,114,130,9,10,22,23,24,25,26,37,38,39,40,41,42,52,53,54,55,56,57,58,
        67,68,69,70,71,72,73,74,83,84,85,86,87,88,89,90,99,100,101,102,103,104,105,106,115,116,117,118,119,120,121,122,
        131,132,133,134,135,136,137,138,146,147,148,149,150,151,152,153,154,162,163,164,165,166,167,168,169,170,178,179,180,181,182,183,
        184,185,186,194,195,196,197,198,199,200,201,202,210,211,212,213,214,215,216,217,218,225,226,227,228,229,230,231,232,233,234,241,
        242,243,244,245,246,247,248,249,250,255,196,0,31,1,0,3,1,1,1,1,1,1,1,1,1,0,0,0,0,0,0,1,
        2,3,4,5,6,7,8,9,10,11,255,196,0,181,17,0,2,1,2,4,4,3,4,7,5,4,4,0,1,2,119,0,
        1,2,3,17,4,5,33,49,6,18,65,81,7,97,113,19,34,50,129,8,20,66,145,161,177,193,9,35,51,82,240,21,
        98,114,209,10,22,36,52,225,37,241,23,24,25,26,38,39,40,41,42,53,54,55,56,57,58,67,68,69,70,71,72,73,
        74,83,84,85,86,87,88,89,90,99,100,101,102,103,104,105,106,115,116,117,118,119,120,121,122,130,131,132,133,134,135,136,
        137,138,146,147,148,149,150,151,152,153,154,162,163,164,165,166,167,168,169,170,178,179,180,181,182,183,184,185,186,194,195,196,
        197,198,199,200,201,202,210,211,212,213,214,215,216,217,218,226,227,228,229,230,231,232,233,234,242,243,244,245,246,247,248,249,
        250,255,218,0,12,3,1,0,2,17,3,17,0,63,0,249,178,138,40,175,210,15,130,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,
        40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,10,40,162,128,63,255,217
    };
    return std::string(reinterpret_cast<const char *>(bytes),sizeof(bytes));
}
static constexpr unsigned solid_jpeg_reference[][3]={{0,0,10895},{127,0,10895},{0,127,10895},{127,127,10895},{64,64,10895}};
std::string gray_jpeg() {
    static constexpr unsigned char bytes[]={
        255,216,255,224,0,16,74,70,73,70,0,1,1,0,0,1,0,1,0,0,255,219,0,67,0,3,2,2,3,2,2,3,
        3,3,3,4,3,3,4,5,8,5,5,4,4,5,10,7,7,6,8,12,10,12,12,11,10,11,11,13,14,18,16,13,
        14,17,14,11,11,16,22,16,17,19,20,21,21,21,12,15,23,24,22,20,24,18,20,21,20,255,192,0,11,8,0,13,
        0,17,1,1,17,0,255,196,0,31,0,0,1,5,1,1,1,1,1,1,0,0,0,0,0,0,0,0,1,2,3,4,
        5,6,7,8,9,10,11,255,196,0,181,16,0,2,1,3,3,2,4,3,5,5,4,4,0,0,1,125,1,2,3,0,
        4,17,5,18,33,49,65,6,19,81,97,7,34,113,20,50,129,145,161,8,35,66,177,193,21,82,209,240,36,51,98,114,
        130,9,10,22,23,24,25,26,37,38,39,40,41,42,52,53,54,55,56,57,58,67,68,69,70,71,72,73,74,83,84,85,
        86,87,88,89,90,99,100,101,102,103,104,105,106,115,116,117,118,119,120,121,122,131,132,133,134,135,136,137,138,146,147,148,
        149,150,151,152,153,154,162,163,164,165,166,167,168,169,170,178,179,180,181,182,183,184,185,186,194,195,196,197,198,199,200,201,
        202,210,211,212,213,214,215,216,217,218,225,226,227,228,229,230,231,232,233,234,241,242,243,244,245,246,247,248,249,250,255,218,
        0,8,1,1,0,0,63,0,248,179,225,111,132,127,212,252,158,157,171,236,15,133,190,17,255,0,83,242,122,118,175,108,
        255,0,132,71,253,143,210,190,52,248,91,162,65,251,158,61,59,87,216,31,11,116,72,63,115,199,167,106,246,207,236,72,
        61,63,74,255,217
    };
    return std::string(reinterpret_cast<const char *>(bytes),sizeof(bytes));
}
static constexpr unsigned gray_jpeg_reference[][3]={{0,0,0},{16,0,38034},{0,12,14791},{16,12,52825},{8,6,25388}};
std::string gradient_jpeg() {
    static constexpr unsigned char bytes[]={
        255,216,255,224,0,16,74,70,73,70,0,1,1,0,0,1,0,1,0,0,255,219,0,67,0,3,2,2,3,2,2,3,
        3,3,3,4,3,3,4,5,8,5,5,4,4,5,10,7,7,6,8,12,10,12,12,11,10,11,11,13,14,18,16,13,
        14,17,14,11,11,16,22,16,17,19,20,21,21,21,12,15,23,24,22,20,24,18,20,21,20,255,219,0,67,1,3,4,
        4,5,4,5,9,5,5,9,20,13,11,13,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,
        20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,20,255,192,
        0,17,8,0,24,0,32,3,1,34,0,2,17,1,3,17,1,255,196,0,31,0,0,1,5,1,1,1,1,1,1,0,
        0,0,0,0,0,0,0,1,2,3,4,5,6,7,8,9,10,11,255,196,0,181,16,0,2,1,3,3,2,4,3,5,
        5,4,4,0,0,1,125,1,2,3,0,4,17,5,18,33,49,65,6,19,81,97,7,34,113,20,50,129,145,161,8,35,
        66,177,193,21,82,209,240,36,51,98,114,130,9,10,22,23,24,25,26,37,38,39,40,41,42,52,53,54,55,56,57,58,
        67,68,69,70,71,72,73,74,83,84,85,86,87,88,89,90,99,100,101,102,103,104,105,106,115,116,117,118,119,120,121,122,
        131,132,133,134,135,136,137,138,146,147,148,149,150,151,152,153,154,162,163,164,165,166,167,168,169,170,178,179,180,181,182,183,
        184,185,186,194,195,196,197,198,199,200,201,202,210,211,212,213,214,215,216,217,218,225,226,227,228,229,230,231,232,233,234,241,
        242,243,244,245,246,247,248,249,250,255,196,0,31,1,0,3,1,1,1,1,1,1,1,1,1,0,0,0,0,0,0,1,
        2,3,4,5,6,7,8,9,10,11,255,196,0,181,17,0,2,1,2,4,4,3,4,7,5,4,4,0,1,2,119,0,
        1,2,3,17,4,5,33,49,6,18,65,81,7,97,113,19,34,50,129,8,20,66,145,161,177,193,9,35,51,82,240,21,
        98,114,209,10,22,36,52,225,37,241,23,24,25,26,38,39,40,41,42,53,54,55,56,57,58,67,68,69,70,71,72,73,
        74,83,84,85,86,87,88,89,90,99,100,101,102,103,104,105,106,115,116,117,118,119,120,121,122,130,131,132,133,134,135,136,
        137,138,146,147,148,149,150,151,152,153,154,162,163,164,165,166,167,168,169,170,178,179,180,181,182,183,184,185,186,194,195,196,
        197,198,199,200,201,202,210,211,212,213,214,215,216,217,218,226,227,228,229,230,231,232,233,234,242,243,244,245,246,247,248,249,
        250,255,218,0,12,3,1,0,2,17,3,17,0,63,0,252,253,210,60,11,247,127,119,250,87,109,164,120,23,238,254,239,
        244,175,80,210,60,11,247,127,119,250,87,111,164,120,23,238,254,239,244,174,92,62,51,204,241,50,46,41,219,222,60,187,
        72,240,47,221,253,223,233,93,190,145,224,95,187,251,191,210,189,67,72,240,47,221,253,223,233,93,190,145,224,95,187,251,
        191,210,190,142,134,51,204,254,136,200,184,167,111,120,194,210,60,11,247,127,119,250,87,111,164,120,23,238,254,239,244,162,
        138,252,182,133,89,31,230,174,69,152,98,52,247,142,219,72,240,47,221,253,223,233,93,190,145,224,95,187,251,191,210,138,
        43,232,232,85,145,253,15,145,102,56,141,61,227,255,217
    };
    return std::string(reinterpret_cast<const char *>(bytes),sizeof(bytes));
}
static constexpr unsigned gradient_jpeg_reference[][3]={{0,0,0},{31,0,53295},{0,23,3852},{31,23,57147},{16,12,29646}};
bool close565(uint16_t actual,uint16_t reference) {
    auto distance=[](unsigned a,unsigned b){return a>b?a-b:b-a;};
    return distance(actual>>11,reference>>11)<=1 && distance((actual>>5)&63,(reference>>5)&63)<=2 && distance(actual&31,reference&31)<=1;
}
std::atomic<bool> *cancel_on_pause=nullptr;
void cancel_preview() {if(cancel_on_pause)cancel_on_pause->store(true);}
void delay_preview() {std::this_thread::sleep_for(std::chrono::milliseconds(5));}
}
void run_phase27_jpeg_tests() {
    using namespace pc;
    JpegPreview preview;
    auto source=phase27_test_jpeg();
    auto decoded=decode_jpeg_preview(source,preview);
    check(decoded.status==Status::Ok && decoded.error==JpegPreviewError::None && preview.pixels && preview.width==2 && preview.height==2 && preview.source_width==2 && preview.source_height==2 && preview.pixel_count==4,"baseline JPEG decodes actual RGB565 pixels with source metadata");
    // Independent libjpeg/Pillow decode of this original fixture gives RGB11,30,88.
    constexpr uint16_t small_reference=uint16_t((11u>>3)<<11 | (30u>>2)<<5 | (88u>>3));
    check(std::all_of(preview.pixels.get(),preview.pixels.get()+preview.pixel_count,[](uint16_t pixel){return close565(pixel,small_reference);}),"baseline JPEG colors agree with independently decoded reference within RGB565 quantization");
    const auto solid=solid_jpeg(),gray=gray_jpeg(),gradient=gradient_jpeg();
    decoded=decode_jpeg_preview(solid,preview);
    check(decoded.status==Status::Ok && preview.width==128 && preview.height==128,"baseline color decoder handles many MCU tiles");
    bool accurate=true;for(const auto &sample:solid_jpeg_reference)accurate=accurate&&close565(preview.pixels[sample[1]*preview.width+sample[0]],uint16_t(sample[2]));
    check(accurate,"solid color pixels agree with independent libjpeg samples");
    decoded=decode_jpeg_preview(gray,preview);
    check(decoded.status==Status::Ok && preview.width==17 && preview.height==13,"grayscale odd dimensions decode without framebuffer padding exposure");
    accurate=true;for(const auto &sample:gray_jpeg_reference)accurate=accurate&&close565(preview.pixels[sample[1]*preview.width+sample[0]],uint16_t(sample[2]));
    check(accurate,"grayscale samples agree with independent reference pixels");
    decoded=decode_jpeg_preview(gradient,preview);
    check(decoded.status==Status::Ok && preview.width==32 && preview.height==24,"color gradient JPEG decodes real nonuniform pixels");
    accurate=true;for(const auto &sample:gradient_jpeg_reference)accurate=accurate&&close565(preview.pixels[sample[1]*preview.width+sample[0]],uint16_t(sample[2]));
    check(accurate,"gradient RGB565 samples agree with independent libjpeg reference");
    JpegPreviewLimits limits;limits.max_width=32;limits.max_height=24;
    decoded=decode_jpeg_preview(solid,preview,limits);
    check(decoded.status==Status::Ok && preview.width==24 && preview.height==24 && preview.pixel_count==576,"MCU downsampling produces bounded aspect-preserving preview");
    accurate=true;for(std::size_t i=0;i<preview.pixel_count;++i)accurate=accurate&&close565(preview.pixels[i],uint16_t(solid_jpeg_reference[0][2]));
    check(accurate,"downsampled preview contains decoded pixels rather than an image placeholder");
    bool rejects=true;
    for(std::size_t size=0;size<source.size();++size) {
        decoded=decode_jpeg_preview(std::string_view(source).substr(0,size),preview);
        if(decoded.status==Status::Ok || preview.pixels || preview.pixel_count || preview.width || preview.height) {rejects=false;break;}
    }
    check(rejects,"every truncated JPEG prefix fails without publishing partially decoded pixels");
    decoded=decode_jpeg_preview(source+"trailing bytes",preview);
    check(decoded.error==JpegPreviewError::Invalid && !preview.pixels,"JPEG viewer rejects extra bytes after EOI");
    auto changed=source;auto sof=changed.find(std::string("\xff\xc0",2));changed[sof+1]=char(0xc2);
    decoded=decode_jpeg_preview(changed,preview);
    check(decoded.error==JpegPreviewError::Unsupported && !preview.pixels,"progressive JPEG viewing is explicitly unsupported");
    changed=source;changed[sof+5]=char(255);changed[sof+6]=char(255);changed[sof+7]=char(255);changed[sof+8]=char(255);
    decoded=decode_jpeg_preview(changed,preview);
    check(decoded.error==JpegPreviewError::ResourceLimit && !preview.pixels,"untrusted huge JPEG dimensions rejected before pixel allocation");
    changed=source;changed[sof+12]=3;decoded=decode_jpeg_preview(changed,preview);
    check(decoded.error==JpegPreviewError::Invalid && !preview.pixels,"JPEG preview refuses undefined quantizer references before decoder call");
    changed=source;auto scan=changed.find(std::string("\xff\xda",2));changed[scan+6]=char(0x33);decoded=decode_jpeg_preview(changed,preview);
    check(decoded.status!=Status::Ok && !preview.pixels,"JPEG preview refuses unavailable Huffman tables without decoder overrun");
    std::atomic<bool> cancel{true};decoded=decode_jpeg_preview(source,preview,{},&cancel);
    check(decoded.error==JpegPreviewError::Cancelled && !preview.pixels,"cancelled image job does not allocate or publish pixels");
    cancel=false;cancel_on_pause=&cancel;decoded=decode_jpeg_preview(solid,preview,{},&cancel,cancel_preview);cancel_on_pause=nullptr;
    check(decoded.error==JpegPreviewError::Cancelled && !preview.pixels && !preview.pixel_count,"MCU callback cancellation discards partial preview safely");
    limits={};limits.max_decode_ms=1;decoded=decode_jpeg_preview(solid,preview,limits,nullptr,delay_preview);
    check(decoded.error==JpegPreviewError::TimedOut && !preview.pixels,"cooperative deadline bounds delayed decoder work and distinguishes timeout");
    limits={};limits.max_width=0;decoded=decode_jpeg_preview(source,preview,limits);
    check(decoded.error==JpegPreviewError::Invalid,"zero-size JPEG preview configuration rejected");
    limits={};limits.max_width=321;decoded=decode_jpeg_preview(source,preview,limits);
    check(decoded.error==JpegPreviewError::ResourceLimit,"JPEG preview cannot exceed fixed output allocation budget");
    decoded=decode_jpeg_preview(std::string(2*1024*1024+1,'x'),preview);
    check(decoded.error==JpegPreviewError::ResourceLimit,"JPEG viewer rejects oversized compressed input");
    bool bounded=true;
    for(unsigned flip=0;flip<64;++flip) {
        changed=source;changed[scan+14+(flip%6)]^=char(1u<<(flip%8));decoded=decode_jpeg_preview(changed,preview);
        if(decoded.status==Status::Ok)bounded=bounded&&preview.pixel_count==4&&bool(preview.pixels);
        else bounded=bounded&&!preview.pixels&&!preview.pixel_count;
    }
    check(bounded,"mutated entropy streams either decode bounded pixels or fail cleanly");
    // High quantizers and altered entropy exercise the widened IDCT arithmetic.
    // A corpus success need not match the original image: only bounds and the
    // failure-publication contract are asserted for these damaged inputs.
    bounded=true;uint32_t random=0x507027u;
    const auto gradient_scan=gradient.find(std::string("\xff\xda",2));
    const auto gradient_entropy=gradient_scan+14;
    for(unsigned mutation=0;mutation<256;++mutation) {
        changed=gradient;
        if(mutation&1)for(std::size_t q=0;(q=changed.find(std::string("\xff\xdb",2),q))!=std::string::npos;q+=2) {
            for(unsigned i=0;i<64;++i)changed[q+5+i]=char(255);
        }
        for(unsigned i=0;i<3;++i) {
            random=random*1664525u+1013904223u;
            auto at=gradient_entropy+random%(changed.size()-gradient_entropy-2);
            changed[at]=char(random>>24);
        }
        decoded=decode_jpeg_preview(changed,preview);
        if(decoded.status==Status::Ok)bounded=bounded&&preview.pixel_count==32*24&&bool(preview.pixels);
        else bounded=bounded&&!preview.pixels&&!preview.pixel_count;
    }
    check(bounded,"high-quantizer and randomized entropy corpus remains bounded without partial publication");
}
