#include "allocation.hpp"
#include <atomic>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
namespace {
std::atomic<std::size_t> live{0},peak{0},calls{0};
struct Header {void *base;std::size_t size;};
void *allocate(std::size_t size,std::size_t alignment) noexcept {
    if(!size)size=1;
    alignment=alignment<alignof(Header)?alignof(Header):alignment;
    if(size>std::numeric_limits<std::size_t>::max()-sizeof(Header)-alignment)return nullptr;
    auto base=std::malloc(size+sizeof(Header)+alignment);if(!base)return nullptr;
    auto address=(reinterpret_cast<std::uintptr_t>(base)+sizeof(Header)+alignment-1)&~(std::uintptr_t(alignment)-1);
    auto header=reinterpret_cast<Header *>(address)-1;header->base=base;header->size=size;
    auto current=live.fetch_add(size)+size;auto high=peak.load();
    while(current>high && !peak.compare_exchange_weak(high,current)){}
    ++calls;return reinterpret_cast<void *>(address);
}
void release(void *p) noexcept {if(p){auto h=reinterpret_cast<Header *>(p)-1;live.fetch_sub(h->size);std::free(h->base);}}
void *required(std::size_t size,std::size_t alignment) {auto p=allocate(size,alignment);if(!p)throw std::bad_alloc();return p;}
}
std::size_t pc_allocation_live(){return live.load();}
std::size_t pc_allocation_peak(){return peak.load();}
std::size_t pc_allocation_calls(){return calls.load();}
void *operator new(std::size_t n){return required(n,alignof(std::max_align_t));}
void *operator new[](std::size_t n){return required(n,alignof(std::max_align_t));}
void *operator new(std::size_t n,const std::nothrow_t &) noexcept{return allocate(n,alignof(std::max_align_t));}
void *operator new[](std::size_t n,const std::nothrow_t &) noexcept{return allocate(n,alignof(std::max_align_t));}
void *operator new(std::size_t n,std::align_val_t a){return required(n,std::size_t(a));}
void *operator new[](std::size_t n,std::align_val_t a){return required(n,std::size_t(a));}
void *operator new(std::size_t n,std::align_val_t a,const std::nothrow_t &) noexcept{return allocate(n,std::size_t(a));}
void *operator new[](std::size_t n,std::align_val_t a,const std::nothrow_t &) noexcept{return allocate(n,std::size_t(a));}
void operator delete(void *p) noexcept {release(p);}
void operator delete[](void *p) noexcept {release(p);}
void operator delete(void *p,std::size_t) noexcept {release(p);}
void operator delete[](void *p,std::size_t) noexcept {release(p);}
void operator delete(void *p,const std::nothrow_t &) noexcept {release(p);}
void operator delete[](void *p,const std::nothrow_t &) noexcept {release(p);}
void operator delete(void *p,std::align_val_t) noexcept {release(p);}
void operator delete[](void *p,std::align_val_t) noexcept {release(p);}
void operator delete(void *p,std::size_t,std::align_val_t) noexcept {release(p);}
void operator delete[](void *p,std::size_t,std::align_val_t) noexcept {release(p);}
void operator delete(void *p,std::align_val_t,const std::nothrow_t &) noexcept {release(p);}
void operator delete[](void *p,std::align_val_t,const std::nothrow_t &) noexcept {release(p);}
