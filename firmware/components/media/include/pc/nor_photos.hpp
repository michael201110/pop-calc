#pragma once
#include "pc/photos.hpp"
#include <array>
// One pinned core, compiled with fixed caches instead of filesystem malloc.
#define LFS_NO_MALLOC
#define LFS_NO_DEBUG
#define LFS_NO_WARN
#define LFS_NO_ERROR
#include "../../third_party/littlefs/lfs.h"

namespace pc {
// Identified means exact software ID/size and a non-boot handle, NOT electrical
// qualification. The fixture/platform owner must establish safe wiring first.
class PhotoNorDevice {
  public:
    virtual ~PhotoNorDevice()=default;
    virtual bool identified_external() const=0;
    virtual uint32_t bytes() const=0;
    virtual Status read(uint32_t address,void *,std::size_t)=0;
    virtual Status program(uint32_t address,const void *,std::size_t)=0;
    virtual Status erase(uint32_t address,std::size_t)=0;
    virtual Status sync()=0;
};
struct PhotoNorRegion {
    uint32_t offset=0,bytes=0; // No default partition or production reservation.
    bool writes_authorized=false;
};
// Single storage-worker owner; no concurrent calls, bus setup, auto-format,
// GPIO access, mounting at startup or inferred electrical qualification.
class NorPhotoStore final:public PhotoStore {
    PhotoNorDevice &device_;
    PhotoNorRegion region_;
    lfs_t fs_{};
    lfs_config config_{};
    std::array<unsigned char,256> read_cache_{},prog_cache_{},file_cache_{};
    std::array<unsigned char,128> lookahead_{};
    bool mounted_=false,writes_=false;
    int error_=0;
    bool valid_region() const;
    bool address(lfs_block_t,lfs_off_t,lfs_size_t,uint32_t &) const;
    static int block_read(const lfs_config *,lfs_block_t,lfs_off_t,void *,lfs_size_t);
    static int block_program(const lfs_config *,lfs_block_t,lfs_off_t,const void *,lfs_size_t);
    static int block_erase(const lfs_config *,lfs_block_t);
    static int block_sync(const lfs_config *);
    Status result(int);
    bool path(PhotoRecord,unsigned,char *,std::size_t) const;
    int open(lfs_file_t &,lfs_file_config &,const char *,int);
  public:
    NorPhotoStore(PhotoNorDevice &,PhotoNorRegion);
    ~NorPhotoStore() override;
    NorPhotoStore(const NorPhotoStore &)=delete;
    NorPhotoStore &operator=(const NorPhotoStore &)=delete;
    // Failed mount never formats or enables writes. Default mount is read-only.
    Status mount(bool request_writes=false);
    Status unmount();
    // Explicit destructive fixture operation, never called by mount/repository.
    Status format(std::string_view confirmation);
    int last_filesystem_error() const {return error_;}
    Status ready() const override {return mounted_?Status::Ok:Status::Unavailable;}
    Status read(PhotoRecord,unsigned,std::size_t,std::string &) override;
    Status read_chunk(unsigned,std::size_t,char *,std::size_t,std::size_t &) override;
    Status write(PhotoRecord,unsigned,std::string_view) override;
    Status remove(unsigned) override;
    Status size(unsigned,std::size_t &) override;
};
} // namespace pc
