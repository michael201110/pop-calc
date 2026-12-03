#include "pc/photos.hpp"
#ifndef ESP_PLATFORM
#include <algorithm>
#include <cerrno>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <limits>
#include <system_error>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <fcntl.h>
#include <io.h>
#include <share.h>
#include <sys/stat.h>
#else
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
namespace pc {
namespace {
namespace fs=std::filesystem;
bool unsafe(const fs::path &path) {
    std::error_code error;auto status=fs::symlink_status(path,error);
    if(error && error!=std::errc::no_such_file_or_directory)return true;
    if(fs::is_symlink(status))return true;
#ifdef _WIN32
    auto attributes=GetFileAttributesW(path.c_str());
    if(attributes!=INVALID_FILE_ATTRIBUTES && (attributes&FILE_ATTRIBUTE_REPARSE_POINT))return true;
#endif
    return false;
}
int open_file(const fs::path &path,bool truncate) {
#ifdef _WIN32
    int descriptor=-1;
    if(_wsopen_s(&descriptor,path.c_str(),_O_BINARY|_O_RDWR|_O_CREAT|(truncate?_O_TRUNC:0),_SH_DENYRW,_S_IREAD|_S_IWRITE))return -1;
    return descriptor;
#else
    return ::open(path.c_str(),O_RDWR|O_CREAT|O_NOFOLLOW|(truncate?O_TRUNC:0),0600);
#endif
}
void close_file(int fd) {
#ifdef _WIN32
    _close(fd);
#else
    ::close(fd);
#endif
}
bool flush_file(int fd) {
#ifdef _WIN32
    return _commit(fd)==0;
#else
    return fsync(fd)==0;
#endif
}
bool write_file(int fd,std::string_view bytes) {
    while(!bytes.empty()) {
#ifdef _WIN32
        int count=_write(fd,bytes.data(),unsigned(std::min<std::size_t>(bytes.size(),65536)));
#else
        auto count=::write(fd,bytes.data(),std::min<std::size_t>(bytes.size(),65536));
#endif
        if(count<0 && errno==EINTR)continue;
        if(count<=0)return false;
        bytes.remove_prefix(std::size_t(count));
    }
    return true;
}
bool replace_file(const fs::path &temporary,const fs::path &target) {
#ifdef _WIN32
    return MoveFileExW(temporary.c_str(),target.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
    return ::rename(temporary.c_str(),target.c_str())==0;
#endif
}
bool directory_flush(const fs::path &path) {
#ifdef _WIN32
    // WRITE_THROUGH rename + committed file above. Windows does not provide the
    // same portable directory-fsync contract; physical power-loss testing remains.
    (void)path;return true;
#else
    int fd=::open(path.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW);
    if (fd < 0)
        return false;
    const bool ok = fsync(fd) == 0;
    ::close(fd);
    return ok;
#endif
}
Status file_size(const fs::path &path,std::size_t &bytes) {
    bytes=0;if(unsafe(path))return Status::Invalid;
    std::error_code error;auto status=fs::status(path,error);
    if(error==std::errc::no_such_file_or_directory || status.type()==fs::file_type::not_found)return Status::Unavailable;
    if(error || !fs::is_regular_file(status))return Status::IoError;
    auto count=fs::file_size(path,error);
    if(error || count>std::numeric_limits<std::size_t>::max())return Status::IoError;
    bytes=std::size_t(count);return Status::Ok;
}
}
std::string FilePhotoStore::path(PhotoRecord kind,unsigned slot) const {
    if(slot>=(kind==PhotoRecord::Catalog?2u:PhotoStore::object_slots))return {};
    char name[32];std::snprintf(name,sizeof(name),kind==PhotoRecord::Catalog?"catalog-%02u.bin":"object-%02u.jpg",slot);
    return (fs::path(root_)/name).string();
}
FilePhotoStore::FilePhotoStore(std::string directory) {
    if(directory.empty())return;
    std::error_code error;auto absolute=fs::absolute(fs::path(directory),error).lexically_normal();
    if(error)return;
    fs::path checked;
    for(const auto &part:absolute) {checked/=part;if(unsafe(checked)) {status_=Status::Invalid;return;}}
    fs::create_directories(absolute,error);
    if(error || !fs::is_directory(absolute,error) || error) {status_=Status::IoError;return;}
    root_=absolute.string();auto lock_path=absolute/".photo-repository.lock";
    if(unsafe(lock_path)) {status_=Status::Invalid;return;}
    lock_=open_file(lock_path,false);
    if(lock_<0) {status_=Status::IoError;return;}
#ifndef _WIN32
    if(flock(lock_,LOCK_EX|LOCK_NB)!=0) {close_file(lock_);lock_=-1;status_=Status::Blocked;return;}
#endif
    status_=Status::Ok;
}
FilePhotoStore::~FilePhotoStore() {if(lock_>=0)close_file(lock_);}
Status FilePhotoStore::size(unsigned slot,std::size_t &bytes) {
    bytes=0;if(status_!=Status::Ok)return status_;auto name=path(PhotoRecord::Object,slot);if(name.empty())return Status::Invalid;return file_size(name,bytes);
}
Status FilePhotoStore::read(PhotoRecord kind,unsigned slot,std::size_t limit,std::string &out) {
    out.clear();if(status_!=Status::Ok)return status_;auto name=path(kind,slot);if(name.empty())return Status::Invalid;
    const auto maximum=kind==PhotoRecord::Catalog?PhotoStore::catalog_bytes:2u*1024*1024;
    if(limit>maximum)return Status::Invalid;
    std::size_t bytes=0;auto result=file_size(name,bytes);if(result!=Status::Ok)return result;if(bytes>limit)return Status::Invalid;
    std::ifstream input(name,std::ios::binary);if(!input)return Status::IoError;
    out.resize(bytes);input.read(out.data(),std::streamsize(bytes));
    if(input.gcount()!=std::streamsize(bytes) || input.peek()!=std::char_traits<char>::eof()) {out.clear();return Status::IoError;}
    return Status::Ok;
}
Status FilePhotoStore::read_chunk(unsigned slot,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) {
    actual=0;if(status_!=Status::Ok)return status_;
    if(count>65536 || (!buffer && count))return Status::Invalid;
    auto name=path(PhotoRecord::Object,slot);if(name.empty())return Status::Invalid;
    std::size_t size=0;auto result=file_size(name,size);if(result!=Status::Ok)return result;if(offset>size || size>2u*1024*1024)return Status::Invalid;
    std::ifstream input(name,std::ios::binary);if(!input)return Status::IoError;
    input.seekg(std::streamoff(offset));if(!input)return Status::IoError;
    auto requested=std::min(count,size-offset);if(!requested)return Status::Ok;
    input.read(buffer,std::streamsize(requested));
    if(input.gcount()!=std::streamsize(requested))return Status::IoError;
    actual=requested;return Status::Ok;
}
Status FilePhotoStore::write(PhotoRecord kind,unsigned slot,std::string_view bytes) {
    if (status_ != Status::Ok)
        return status_;
    const auto name = path(kind, slot);
    if (name.empty())
        return Status::Invalid;
    const auto maximum=kind==PhotoRecord::Catalog?PhotoStore::catalog_bytes:2u*1024*1024;
    if(bytes.size()>maximum)return Status::Invalid;
    auto temporary=fs::path(name+".pending"),target=fs::path(name);
    if(unsafe(target) || unsafe(temporary))return Status::Invalid;
    int fd=open_file(temporary,true);if(fd<0)return Status::IoError;
    bool written=write_file(fd,bytes) && flush_file(fd);close_file(fd);
    if(!written)return Status::IoError;
    if(!replace_file(temporary,target))return Status::IoError;
    return directory_flush(root_)?Status::Ok:Status::IoError;
}
Status FilePhotoStore::remove(unsigned slot) {
    if (status_ != Status::Ok)
        return status_;
    const auto name = path(PhotoRecord::Object, slot);
    if (name.empty())
        return Status::Invalid;
    if(unsafe(name))return Status::Invalid;
    std::error_code error;auto state=fs::symlink_status(name,error);
    if(error==std::errc::no_such_file_or_directory || state.type()==fs::file_type::not_found)return Status::Unavailable;
    if(error || !fs::is_regular_file(state))return Status::Invalid;
    bool removed=fs::remove(name,error);if(error || !removed)return Status::IoError;
    return directory_flush(root_)?Status::Ok:Status::IoError;
}
} // namespace pc
#endif
