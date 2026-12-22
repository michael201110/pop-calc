#include "pc/jpeg_preview.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <cstring>
#include <new>
#include <utility>

// Retained licensed C core, with the small portability changes in provenance.
// This inclusion is the only compilation of tjpgd.c in the project.
#include "third_party/tjpgd/tjpgd.c"

namespace pc {
namespace {
using Clock=std::chrono::steady_clock;
constexpr std::size_t pool_bytes=8192;
struct DecodeContext {
    std::string_view input;
    std::size_t offset=0,written=0;
    Clock::time_point deadline;
    const std::atomic<bool> *cancel=nullptr;
    void (*pause)()=nullptr;
    JpegPreview *image=nullptr;
    uint32_t native_width=0,native_height=0,tiles=0;
    JpegPreviewError error=JpegPreviewError::None;
    bool stopped() {
        if(cancel && cancel->load(std::memory_order_relaxed))error=JpegPreviewError::Cancelled;
        else if(Clock::now()>=deadline)error=JpegPreviewError::TimedOut;
        return error!=JpegPreviewError::None;
    }
};
JpegPreviewResult result(JpegPreviewError error) {
    switch(error) {
    case JpegPreviewError::None:return {Status::Ok,error};
    case JpegPreviewError::Unsupported:return {Status::Unavailable,error};
    case JpegPreviewError::Cancelled:
    case JpegPreviewError::TimedOut:
    case JpegPreviewError::ResourceLimit:return {Status::Blocked,error};
    case JpegPreviewError::OutOfMemory:return {Status::Unavailable,error};
    default:return {Status::Invalid,JpegPreviewError::Invalid};
    }
}
struct Header {uint32_t width=0,height=0;};
// Restrict the vendor decoder to the baseline subset it actually implements.
// Validate all segment boundaries and coding-table references before letting
// the C decoder access its work pool. No allocation is made in this pass.
JpegPreviewError inspect(DecodeContext &context,const JpegPreviewLimits &limits,Header &header) {
    const auto bytes=context.input;
    auto u=[&](std::size_t p){return static_cast<unsigned char>(bytes[p]);};
    if(bytes.size()<4 || u(0)!=255 || u(1)!=216)return JpegPreviewError::Invalid;
    std::size_t p=2;unsigned segments=0,components=0;bool frame=false,scanned=false;
    std::array<unsigned,3> component_ids{},quantizer_ids{};
    std::array<bool,4> quantizers{};
    std::array<std::array<bool,2>,2> huffman{};
    while(p<bytes.size() && ++segments<=4096) {
        if(context.stopped())return context.error;
        if(u(p++)!=255)return JpegPreviewError::Invalid;
        // The vendored baseline parser expects one prefix byte per segment.
        if(p>=bytes.size() || u(p)==255)return JpegPreviewError::Unsupported;
        const unsigned marker=u(p++);
        if(marker==217)return frame && scanned && p==bytes.size()?JpegPreviewError::None:JpegPreviewError::Invalid;
        if(marker==0 || marker==216 || marker==1 || (marker>=208 && marker<=215))return JpegPreviewError::Invalid;
        if(p+2>bytes.size())return JpegPreviewError::Invalid;
        const unsigned length=(u(p)<<8)|u(p+1);
        if(length<2 || length>bytes.size()-p)return JpegPreviewError::Invalid;
        const auto begin=p+2,end=p+length;
        if(marker>=192 && marker<=207 && marker!=196 && marker!=200 && marker!=204) {
            if(marker!=192)return JpegPreviewError::Unsupported;
            if(frame || length<8)return JpegPreviewError::Invalid;
            if(u(begin)!=8)return JpegPreviewError::Unsupported;
            header.height=(u(begin+1)<<8)|u(begin+2);header.width=(u(begin+3)<<8)|u(begin+4);components=u(begin+5);
            if(!header.width || !header.height)return JpegPreviewError::Invalid;
            if(header.width>8192 || header.height>8192 || uint64_t(header.width)*header.height>limits.max_source_pixels)return JpegPreviewError::ResourceLimit;
            if(components!=1 && components!=3)return JpegPreviewError::Unsupported;
            if(length!=8+3*components)return JpegPreviewError::Invalid;
            for(unsigned i=0;i<components;++i) {
                const auto at=begin+6+3*i;component_ids[i]=u(at);quantizer_ids[i]=u(at+2);
                if(quantizer_ids[i]>3)return JpegPreviewError::Invalid;
                for(unsigned j=0;j<i;++j)if(component_ids[j]==component_ids[i])return JpegPreviewError::Invalid;
                if(components==3 && component_ids[i]!=i+1)return JpegPreviewError::Unsupported;
                unsigned sampling=u(at+1);
                if(i==0 && sampling!=0x11 && sampling!=0x21 && sampling!=0x22)return JpegPreviewError::Unsupported;
                if(i>0 && sampling!=0x11)return JpegPreviewError::Unsupported;
            }
            frame=true;
        } else if(marker==219) {
            if(begin==end || end-begin>JD_SZBUF)return JpegPreviewError::Invalid;
            std::size_t q=begin;
            while(q<end) {
                unsigned info=u(q++),id=info&15;
                if((info>>4)!=0)return JpegPreviewError::Unsupported;
                if(id>3 || end-q<64)return JpegPreviewError::Invalid;
                if(quantizers[id])return JpegPreviewError::Unsupported;
                for(unsigned i=0;i<64;++i)if(!u(q+i))return JpegPreviewError::Invalid;
                q+=64;quantizers[id]=true;
            }
        } else if(marker==196) {
            if(begin==end || end-begin>JD_SZBUF)return JpegPreviewError::Invalid;
            std::size_t q=begin;
            while(q<end) {
                const unsigned info=u(q++),cls=info>>4,id=info&15;
                if(cls>1 || id>3 || end-q<16)return JpegPreviewError::Invalid;
                if(id>1 || huffman[cls][id])return JpegPreviewError::Unsupported;
                unsigned symbols=0;int remaining=1;
                for(unsigned i=0;i<16;++i) {unsigned count=u(q++);symbols+=count;remaining=remaining*2-int(count);if(remaining<=0)return JpegPreviewError::Invalid;}
                if(!symbols || symbols>(cls?162u:12u) || symbols>end-q)return JpegPreviewError::Invalid;
                std::array<bool,256> values{};
                for(unsigned i=0;i<symbols;++i) {
                    unsigned value=u(q+i);
                    if(values[value] || (!cls && value>11) || (cls && ((value&15)>10 || (!(value&15) && value!=0 && value!=240))))return JpegPreviewError::Invalid;
                    values[value]=true;
                }
                q+=symbols;huffman[cls][id]=true;
            }
        } else if(marker==218) {
            if(!frame || scanned || length<6)return JpegPreviewError::Unsupported;
            if(u(begin)!=components || length!=6+2*components)return JpegPreviewError::Unsupported;
            if(u(end-3)!=0 || u(end-2)!=63 || u(end-1)!=0)return JpegPreviewError::Unsupported;
            for(unsigned i=0;i<components;++i) {
                unsigned expected=i?1:0;
                if(u(begin+1+2*i)!=component_ids[i] || u(begin+2+2*i)!=(expected?0x11:0))return JpegPreviewError::Unsupported;
                if(!quantizers[quantizer_ids[i]] || !huffman[0][expected] || !huffman[1][expected])return JpegPreviewError::Invalid;
            }
            p=end;auto entropy=p;
            while(p<bytes.size()) {
                if((p&1023)==0 && context.stopped())return context.error;
                if(u(p)!=255) {++p;continue;}
                if(p+1>=bytes.size())return JpegPreviewError::Invalid;
                if(u(p+1)==0 || (u(p+1)>=208 && u(p+1)<=215)) {p+=2;continue;}
                if(p==entropy)return JpegPreviewError::Invalid;
                if(u(p+1)!=217)return JpegPreviewError::Unsupported;
                break;
            }
            scanned=true;continue;
        } else if(marker==221) {
            if(length!=4)return JpegPreviewError::Invalid;
        } else if(marker==238 && end-begin>=12 && bytes.substr(begin,5)=="Adobe" && u(begin+11)!=1) {
            return JpegPreviewError::Unsupported;
        } else if(marker==200 || marker==204)return JpegPreviewError::Unsupported;
        p=end;
    }
    return JpegPreviewError::Invalid;
}
std::size_t input_block(JDEC *decoder,uint8_t *buffer,std::size_t count) {
    auto &context=*static_cast<DecodeContext *>(decoder->device);
    if(context.stopped() || context.offset>context.input.size())return 0;
    auto actual=std::min(count,context.input.size()-context.offset);
    if(buffer && actual)std::memcpy(buffer,context.input.data()+context.offset,actual);
    context.offset+=actual;return actual;
}
int output_block(JDEC *decoder,void *pixels,JRECT *region) {
    auto &context=*static_cast<DecodeContext *>(decoder->device);
    if(context.stopped())return 0;
    if((++context.tiles&15u)==0 && context.pause)context.pause();
    if(context.stopped())return 0;
    if(!pixels || !region || region->left>region->right || region->top>region->bottom || region->right>=context.native_width || region->bottom>=context.native_height) {context.error=JpegPreviewError::Invalid;return 0;}
    auto &image=*context.image;
    const uint32_t left=(uint32_t(region->left)*image.width+context.native_width-1)/context.native_width;
    const uint32_t right=((uint32_t(region->right)+1)*image.width+context.native_width-1)/context.native_width;
    const uint32_t top=(uint32_t(region->top)*image.height+context.native_height-1)/context.native_height;
    const uint32_t bottom=((uint32_t(region->bottom)+1)*image.height+context.native_height-1)/context.native_height;
    if(right>image.width || bottom>image.height) {context.error=JpegPreviewError::Invalid;return 0;}
    const auto *source=static_cast<const uint16_t *>(pixels);
    const auto stride=uint32_t(region->right)-region->left+1;
    for(uint32_t y=top;y<bottom;++y)for(uint32_t x=left;x<right;++x) {
        const auto sx=x*context.native_width/image.width,sy=y*context.native_height/image.height;
        if(sx<region->left || sx>region->right || sy<region->top || sy>region->bottom) {context.error=JpegPreviewError::Invalid;return 0;}
        image.pixels[std::size_t(y)*image.width+x]=source[std::size_t(sy-region->top)*stride+(sx-region->left)];
        ++context.written;
    }
    return 1;
}
}
const char *jpeg_preview_error_name(JpegPreviewError error) {
    switch(error) {
    case JpegPreviewError::None:return "none";
    case JpegPreviewError::Unsupported:return "JPEG format unsupported for viewing";
    case JpegPreviewError::Invalid:return "Invalid or damaged JPEG";
    case JpegPreviewError::Cancelled:return "JPEG view cancelled";
    case JpegPreviewError::TimedOut:return "JPEG decode timed out";
    case JpegPreviewError::OutOfMemory:return "JPEG preview memory unavailable";
    case JpegPreviewError::ResourceLimit:return "JPEG preview resource limit";
    }
    return "Invalid JPEG status";
}
JpegPreviewResult decode_jpeg_preview(std::string_view bytes,JpegPreview &out,JpegPreviewLimits limits,const std::atomic<bool> *cancel,void (*pause)()) {
    out={};
    if(!bytes.data() && !bytes.empty())return result(JpegPreviewError::Invalid);
    if(!limits.max_width || !limits.max_height || !limits.max_input_bytes || !limits.max_source_pixels || !limits.max_decode_ms)return result(JpegPreviewError::Invalid);
    if(limits.max_width>320 || limits.max_height>240 || limits.max_input_bytes>2*1024*1024 || limits.max_source_pixels>16ull*1024*1024 || limits.max_decode_ms>10000 || bytes.size()>limits.max_input_bytes)return result(JpegPreviewError::ResourceLimit);
    DecodeContext context;context.input=bytes;context.cancel=cancel;context.pause=pause;context.deadline=Clock::now()+std::chrono::milliseconds(limits.max_decode_ms);
    if(context.stopped())return result(context.error);
    Header header;auto error=inspect(context,limits,header);if(error!=JpegPreviewError::None)return result(error);
    uint32_t width=header.width,height=header.height;
    if(width>limits.max_width || height>limits.max_height) {
        if(uint64_t(width)*limits.max_height>uint64_t(height)*limits.max_width) {height=std::max<uint32_t>(1,uint32_t(uint64_t(height)*limits.max_width/width));width=limits.max_width;}
        else {width=std::max<uint32_t>(1,uint32_t(uint64_t(width)*limits.max_height/height));height=limits.max_height;}
    }
    JpegPreview image;image.width=uint16_t(width);image.height=uint16_t(height);image.source_width=header.width;image.source_height=header.height;image.pixel_count=std::size_t(width)*height;
    image.pixels.reset(new(std::nothrow) uint16_t[image.pixel_count]());
    std::unique_ptr<uint8_t[]> pool(new(std::nothrow) uint8_t[pool_bytes]());
    if(!image.pixels || !pool)return result(JpegPreviewError::OutOfMemory);
    if(context.stopped())return result(context.error);
    JDEC decoder{};auto prepared=jd_prepare(&decoder,input_block,pool.get(),pool_bytes,&context);
    if(context.stopped())return result(context.error);
    if(prepared!=JDR_OK)return result(prepared==JDR_MEM1 || prepared==JDR_MEM2?JpegPreviewError::ResourceLimit:prepared==JDR_FMT2 || prepared==JDR_FMT3?JpegPreviewError::Unsupported:JpegPreviewError::Invalid);
    if(decoder.width!=header.width || decoder.height!=header.height)return result(JpegPreviewError::Invalid);
    uint8_t scale=0;
    while(scale<3 && (header.width>>(scale+1))>=width && (header.height>>(scale+1))>=height)++scale;
    context.native_width=header.width>>scale;context.native_height=header.height>>scale;context.image=&image;
    auto decoded=jd_decomp(&decoder,output_block,scale);
    if(context.stopped())return result(context.error);
    if(decoded!=JDR_OK || context.written!=image.pixel_count)return result(JpegPreviewError::Invalid);
    out=std::move(image);return result(JpegPreviewError::None);
}
} // namespace pc
