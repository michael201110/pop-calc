#include "pc/nor_photos.hpp"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <new>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif
namespace pc {
namespace {constexpr uint32_t sector=4096,chip_bytes=64u*1024*1024;}
NorPhotoStore::NorPhotoStore(PhotoNorDevice &device,PhotoNorRegion region):device_(device),region_(region) {
    config_.context=this;config_.read=block_read;config_.prog=block_program;
    config_.erase=block_erase;config_.sync=block_sync;
    config_.read_size=16;config_.prog_size=256;config_.block_size=sector;
    config_.block_count=region.bytes/sector;config_.block_cycles=500;
    config_.cache_size=256;config_.lookahead_size=128;
    config_.read_buffer=read_cache_.data();config_.prog_buffer=prog_cache_.data();
    config_.lookahead_buffer=lookahead_.data();config_.name_max=40;
    config_.file_max=2*1024*1024;config_.attr_max=0;
}
NorPhotoStore::~NorPhotoStore() {unmount();}
bool NorPhotoStore::valid_region() const {
    return device_.identified_external() && device_.bytes()==chip_bytes &&
        region_.offset%sector==0 && region_.bytes%sector==0 && region_.bytes>=16*sector &&
        region_.offset<chip_bytes && region_.bytes<=chip_bytes-region_.offset;
}
bool NorPhotoStore::address(lfs_block_t block,lfs_off_t off,lfs_size_t size,uint32_t &out) const {
    if(!valid_region() || block>=config_.block_count || off>sector || size>sector-off)return false;
    out=region_.offset+block*sector+off;return true;
}
int NorPhotoStore::block_read(const lfs_config *c,lfs_block_t b,lfs_off_t o,void *p,lfs_size_t n) {
    auto &s=*static_cast<NorPhotoStore *>(c->context);uint32_t a=0;
    return s.address(b,o,n,a) && (!n||p) && s.device_.read(a,p,n)==Status::Ok?0:LFS_ERR_IO;
}
int NorPhotoStore::block_program(const lfs_config *c,lfs_block_t b,lfs_off_t o,const void *p,lfs_size_t n) {
    auto &s=*static_cast<NorPhotoStore *>(c->context);uint32_t a=0;
    return s.writes_ && s.address(b,o,n,a) && (!n||p) && s.device_.program(a,p,n)==Status::Ok?0:LFS_ERR_IO;
}
int NorPhotoStore::block_erase(const lfs_config *c,lfs_block_t b) {
    auto &s=*static_cast<NorPhotoStore *>(c->context);uint32_t a=0;
    return s.writes_ && s.address(b,0,sector,a) && s.device_.erase(a,sector)==Status::Ok?0:LFS_ERR_IO;
}
int NorPhotoStore::block_sync(const lfs_config *c) {
    auto &s=*static_cast<NorPhotoStore *>(c->context);
    return !s.writes_ || s.device_.sync()==Status::Ok?0:LFS_ERR_IO;
}
Status NorPhotoStore::result(int code) {
    error_=code;
    if(code>=0)return Status::Ok;
    if(code==LFS_ERR_NOENT)return Status::Unavailable;
    if(code==LFS_ERR_INVAL || code==LFS_ERR_ISDIR)return Status::Invalid;
    return Status::IoError;
}
Status NorPhotoStore::mount(bool request_writes) {
    if(mounted_)return Status::Blocked;
    writes_=false;
    if(!valid_region())return Status::Invalid;
    if(request_writes && !region_.writes_authorized)return Status::Blocked;
    auto r=lfs_mount(&fs_,&config_);
    if(r<0)return result(r); // Never substitute lfs_format here.
    mounted_=true;writes_=request_writes;return result(0);
}
Status NorPhotoStore::unmount() {
    if(!mounted_)return Status::Unavailable;
    auto r=lfs_unmount(&fs_);mounted_=false;writes_=false;return result(r);
}
Status NorPhotoStore::format(std::string_view confirmation) {
    if(mounted_ || !region_.writes_authorized || confirmation!="ERASE EXTERNAL PHOTO VOLUME")return Status::Blocked;
    if(!valid_region())return Status::Invalid;
    writes_=true;auto r=lfs_format(&fs_,&config_);writes_=false;return result(r);
}
bool NorPhotoStore::path(PhotoRecord kind,unsigned slot,char *out,std::size_t count) const {
    if((kind!=PhotoRecord::Catalog && kind!=PhotoRecord::Object) || slot>=(kind==PhotoRecord::Catalog?2u:object_slots))return false;
    auto n=std::snprintf(out,count,kind==PhotoRecord::Catalog?"catalog-%02u.bin":"object-%02u.jpg",slot);
    return n>0 && std::size_t(n)<count;
}
int NorPhotoStore::open(lfs_file_t &file,lfs_file_config &cfg,const char *name,int flags) {
    file={};cfg={};cfg.buffer=file_cache_.data();return lfs_file_opencfg(&fs_,&file,name,flags,&cfg);
}
Status NorPhotoStore::size(unsigned slot,std::size_t &out) {
    out=0;if(!mounted_)return Status::Unavailable;char name[32];
    if(!path(PhotoRecord::Object,slot,name,sizeof(name)))return Status::Invalid;
    lfs_info info{};auto r=lfs_stat(&fs_,name,&info);if(r<0)return result(r);
    if(info.type!=LFS_TYPE_REG || info.size>2u*1024*1024)return Status::Invalid;
    out=info.size;return result(0);
}
Status NorPhotoStore::read(PhotoRecord kind,unsigned slot,std::size_t limit,std::string &out) {
    out.clear();if(!mounted_)return Status::Unavailable;char name[32];
    if(!path(kind,slot,name,sizeof(name)) || limit>(kind==PhotoRecord::Catalog?catalog_bytes:2u*1024*1024))return Status::Invalid;
    lfs_info info{};auto r=lfs_stat(&fs_,name,&info);if(r<0)return result(r);
    if(info.type!=LFS_TYPE_REG || info.size>limit)return Status::Invalid;
#ifdef ESP_PLATFORM
    if(info.size>out.capacity() && heap_caps_get_largest_free_block(MALLOC_CAP_8BIT)<std::size_t(info.size)+16384)return Status::Unavailable;
#endif
#if defined(__cpp_exceptions)
    try {out.resize(info.size);}catch(const std::bad_alloc &) {return Status::Unavailable;}
#else
    out.resize(info.size);
#endif
    lfs_file_t f{};lfs_file_config cfg{};r=open(f,cfg,name,LFS_O_RDONLY);
    if(r<0) {out.clear();return result(r);}
    auto n=lfs_file_read(&fs_,&f,out.data(),info.size);auto closed=lfs_file_close(&fs_,&f);
    if(n!=lfs_ssize_t(info.size) || closed<0) {out.clear();return result(n<0?n:closed<0?closed:LFS_ERR_IO);}
    return result(0);
}
Status NorPhotoStore::read_chunk(unsigned slot,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) {
    actual=0;if(count>65536 || (!buffer && count))return Status::Invalid;
    if(buffer)std::fill_n(buffer,count,char(0));
    std::size_t bytes=0;auto status=size(slot,bytes);if(status!=Status::Ok)return status;
    if(offset>bytes)return Status::Invalid;
    char name[32];if(!path(PhotoRecord::Object,slot,name,sizeof(name)))return Status::Invalid;
    lfs_file_t f{};lfs_file_config cfg{};auto r=open(f,cfg,name,LFS_O_RDONLY);if(r<0)return result(r);
    auto wanted=std::min(count,bytes-offset);auto pos=lfs_file_seek(&fs_,&f,lfs_soff_t(offset),LFS_SEEK_SET);
    auto n=pos<0?pos:wanted?lfs_file_read(&fs_,&f,buffer,lfs_size_t(wanted)):0;auto closed=lfs_file_close(&fs_,&f);
    if(n!=lfs_ssize_t(wanted) || closed<0) {if(buffer)std::fill_n(buffer,count,char(0));return result(n<0?n:closed<0?closed:LFS_ERR_IO);}
    actual=std::size_t(n);return result(0);
}
Status NorPhotoStore::write(PhotoRecord kind,unsigned slot,std::string_view bytes) {
    if(!mounted_)return Status::Unavailable;
    if(!writes_)return Status::Blocked;
    char name[32];if(!path(kind,slot,name,sizeof(name)) || bytes.size()>(kind==PhotoRecord::Catalog?catalog_bytes:2u*1024*1024))return Status::Invalid;
    char temporary[48];std::snprintf(temporary,sizeof(temporary),"%s.pending",name);
    lfs_file_t f{};lfs_file_config cfg{};auto r=open(f,cfg,temporary,LFS_O_WRONLY|LFS_O_CREAT|LFS_O_TRUNC);if(r<0)return result(r);
    auto n=lfs_file_write(&fs_,&f,bytes.data(),lfs_size_t(bytes.size()));
    auto synced=n==lfs_ssize_t(bytes.size())?lfs_file_sync(&fs_,&f):LFS_ERR_IO;
    auto closed=lfs_file_close(&fs_,&f);
    if(n!=lfs_ssize_t(bytes.size()) || synced<0 || closed<0)return result(n<0?n:synced<0?synced:closed<0?closed:LFS_ERR_IO);
    // LittleFS rename atomically replaces the previous committed target.
    return result(lfs_rename(&fs_,temporary,name));
}
Status NorPhotoStore::remove(unsigned slot) {
    if(!mounted_)return Status::Unavailable;
    if(!writes_)return Status::Blocked;
    char name[32];if(!path(PhotoRecord::Object,slot,name,sizeof(name)))return Status::Invalid;
    return result(lfs_remove(&fs_,name));
}
} // namespace pc
