#pragma once
#include <array>
#include "../../../components/media/include/pc/w25q512_id.hpp"
#include <cstdint>
#include <cstddef>
namespace flash23d {
constexpr uint32_t size=0x04000000, sector=4096;
// Sacrificial fixture only: base + address bits12..25 + all16MiB window ends/start48MiB.
constexpr std::array<uint32_t,20> scratch={0,0x1000,0x2000,0x4000,0x8000,
 0x10000,0x20000,0x40000,0x80000,0x100000,0x200000,0x400000,0x800000,
 0x1000000,0x2000000,0x0fff000,0x1fff000,0x2fff000,0x3000000,0x3fff000};
constexpr bool in_range(uint32_t a,size_t n){return a<size && n>0 && n<=size_t(size-a);}
constexpr bool writable(uint32_t a,size_t n){
 if(!in_range(a,n))return false;
 for(auto s:scratch)if(a>=s && uint64_t(a)+n<=uint64_t(s)+sector)return true;
 return false;
}
inline uint8_t pattern(uint32_t base,uint32_t i){
 uint32_t x=(base+i)^0xa5c31f27u;x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;x^=x>>16;
 return static_cast<uint8_t>(x);
}
inline const char* jtag(bool pad_off,bool usb_off,bool select,bool high){
 if(pad_off&&usb_off)return "DISABLED";
 if(pad_off)return "USB";
 if(usb_off)return "PADS";
 return !select||high?"USB":"PADS";
}
}
