#pragma once
#include "pc/board.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>

namespace pc {
struct PhotoInfo {
    uint32_t id=0,bytes=0,width=0,height=0,crc32=0;
    std::string name;
};
struct PhotoCatalog {
    std::array<PhotoInfo,64> entries{};
    std::size_t count=0;
    uint64_t used_bytes=0,capacity_bytes=0;
};
struct PhotoCapacity {uint64_t used_bytes=0,capacity_bytes=0;std::size_t files=0,max_files=64;};
struct PhotoLimits {
    std::size_t max_files=64,max_jpeg_bytes=2*1024*1024;
    uint64_t capacity_bytes=48ull*1024*1024; // Software quota, not flash qualification.
};
enum class PhotoRecord {Catalog,Object};
class PhotoStore {
  public:
    static constexpr unsigned object_slots=66;
    static constexpr std::size_t catalog_bytes=8192;
    virtual ~PhotoStore()=default;
    virtual Status ready() const=0;
    // Unavailable means this individual record does not exist if ready()==Ok.
    virtual Status read(PhotoRecord,unsigned slot,std::size_t limit,std::string &)=0;
    virtual Status read_chunk(unsigned slot,std::size_t offset,char *,std::size_t capacity,std::size_t &actual)=0;
    virtual Status write(PhotoRecord,unsigned slot,std::string_view)=0;
    virtual Status remove(unsigned object_slot)=0;
    virtual Status size(unsigned object_slot,std::size_t &)=0;
};
class UnavailablePhotoStore final:public PhotoStore {
  public:
    Status ready() const override {return Status::Unavailable;}
    Status read(PhotoRecord,unsigned,std::size_t,std::string &out) override {out.clear();return Status::Unavailable;}
    Status read_chunk(unsigned,std::size_t,char *,std::size_t,std::size_t &actual) override {actual=0;return Status::Unavailable;}
    Status write(PhotoRecord,unsigned,std::string_view) override {return Status::Unavailable;}
    Status remove(unsigned) override {return Status::Unavailable;}
    Status size(unsigned,std::size_t &bytes) override {bytes=0;return Status::Unavailable;}
};

// Single storage-worker owner. No camera capture/decoding or filesystem format.
// Backend and repository must outlive every queued request using them.
class PhotoRepository {
    struct Entry {PhotoInfo info;unsigned slot=0;};
    struct Manifest {std::array<Entry,64> entries{};std::size_t count=0;uint64_t generation=0;uint32_t next_id=1;};
    PhotoStore &store_;
    PhotoLimits limits_;
    std::array<Manifest,2> manifests_{};
    std::array<bool,2> valid_{};
    unsigned active_=0;
    bool loaded_=false,cleanup_pending_=false,recovery_required_=false;
    std::string error_;
    Status open();
    Status commit(const Manifest &);
    bool decode(std::string_view,Manifest &) const;
    std::string encode(const Manifest &) const;
    void cleanup();
    const Entry *find(uint32_t) const;
    const Entry *find(std::string_view) const;
    Status verify_entry(const Entry &);
  public:
    explicit PhotoRepository(PhotoStore &store,PhotoLimits limits={}):store_(store),limits_(limits){}
    Status list(PhotoCatalog &);
    Status capacity(PhotoCapacity &);
    Status store(std::string_view jpeg,uint32_t &created_id);
    Status import_jpeg(std::string_view jpeg,PhotoInfo &created);
    Status verify(uint32_t id);
    Status verify(std::string_view name);
    Status erase(uint32_t id);
    Status erase(std::string_view name);
    Status read(uint32_t id,std::string &jpeg);
    Status read(std::string_view name,std::string &jpeg);
    Status read_chunk(uint32_t id,std::size_t offset,char *,std::size_t capacity,std::size_t &actual);
    Status read_chunk(std::string_view name,std::size_t offset,char *,std::size_t capacity,std::size_t &actual);
    const std::string &last_error() const {return error_;}
    bool cleanup_pending() const {return cleanup_pending_;}
    bool recovery_required() const {return recovery_required_;}
};

#ifndef ESP_PLATFORM
// This host backend never exists in an embedded build. The root is a trusted
// application setting; record paths are fixed internally, never user filenames.
class FilePhotoStore final:public PhotoStore {
    std::string root_;
    Status status_=Status::Unavailable;
    int lock_=-1;
    std::string path(PhotoRecord,unsigned) const;
  public:
    explicit FilePhotoStore(std::string directory);
    ~FilePhotoStore() override;
    FilePhotoStore(const FilePhotoStore &)=delete;
    FilePhotoStore &operator=(const FilePhotoStore &)=delete;
    Status ready() const override {return status_;}
    Status read(PhotoRecord,unsigned,std::size_t limit,std::string &) override;
    Status read_chunk(unsigned,std::size_t,char *,std::size_t capacity,std::size_t &actual) override;
    Status write(PhotoRecord,unsigned,std::string_view) override;
    Status remove(unsigned) override;
    Status size(unsigned,std::size_t &) override;
};
#endif
} // namespace pc
