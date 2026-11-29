#include "pc/storage.hpp"
#include <limits>
#include <sstream>
namespace pc {
namespace {
uint32_t checksum(std::string_view s) {
    uint32_t h=2166136261u;for(unsigned char c:s)h=(h^c)*16777619u;return h;
}
bool decode(std::string_view bytes,uint64_t &generation,std::string &payload) {
    if(bytes.size()>SessionStore::max_bytes)return false;
    auto end=bytes.find('\n');if(end==std::string_view::npos)return false;
    std::istringstream in{std::string(bytes.substr(0,end))};
    std::string magic,tail;unsigned version;std::size_t size;uint32_t hash;
    if(!(in>>magic>>version>>generation>>size>>hash) || (in>>tail) || magic!="POPCALC" || version!=1 || !generation)return false;
    payload=bytes.substr(end+1);
    return payload.size()==size && checksum(std::to_string(generation)+" "+payload)==hash;
}
}
Status SessionJournal::load(std::string &payload,const std::function<bool(std::string_view)> &validator) {
    generation_=0;slot_=1;payload.clear();bool found=false,unavailable=true;
    for(unsigned i=0;i<2;++i) {
        std::string bytes,candidate;uint64_t generation=0;
        auto status=store_.read(i,bytes);
        unavailable=unavailable && status==Status::Unavailable;
        if(status==Status::Ok && decode(bytes,generation,candidate) && generation>generation_ && (!validator || validator(candidate))) {
            generation_=generation;slot_=i;payload=std::move(candidate);found=true;
        }
    }
    return found?Status::Ok:unavailable?Status::Unavailable:Status::Invalid;
}
Status SessionJournal::save(std::string_view payload) {
    if(payload.size()+128>SessionStore::max_bytes || generation_==std::numeric_limits<uint64_t>::max())return Status::Invalid;
    auto generation=generation_+1;
    std::string bytes="POPCALC 1 "+std::to_string(generation)+" "+std::to_string(payload.size())+" "+std::to_string(checksum(std::to_string(generation)+" "+std::string(payload)))+"\n"+std::string(payload);
    unsigned next=1-slot_;auto result=store_.write(next,bytes);
    if(result!=Status::Ok)return result;
    std::string verify,decoded;uint64_t number=0;
    if(store_.read(next,verify)!=Status::Ok || !decode(verify,number,decoded) || number!=generation || decoded!=payload)return Status::IoError;
    generation_=generation;slot_=next;return Status::Ok;
}
}
#ifndef ESP_PLATFORM
#include <cstdio>
#include <fstream>
#ifdef _WIN32
#include <io.h>
#include <windows.h>
#else
#include <unistd.h>
#endif
namespace pc {
Status FileSessionStore::read(unsigned slot,std::string &out) {
    if(slot>1)return Status::Invalid;
    std::ifstream file(base_+"."+std::to_string(slot),std::ios::binary|std::ios::ate);
    if(!file)return Status::Unavailable;
    auto size=file.tellg();if(size<0 || size>std::streamoff(max_bytes))return Status::Invalid;
    out.resize(std::size_t(size));file.seekg(0);file.read(out.data(),size);
    return file?Status::Ok:Status::IoError;
}
Status FileSessionStore::write(unsigned slot,std::string_view bytes) {
    if(slot>1 || bytes.size()>max_bytes)return Status::Invalid;
    auto path=base_+"."+std::to_string(slot),temp=path+".tmp";
    auto file=std::fopen(temp.c_str(),"wb");if(!file)return Status::IoError;
    bool ok=std::fwrite(bytes.data(),1,bytes.size(),file)==bytes.size() && std::fflush(file)==0;
#ifdef _WIN32
    ok=ok && _commit(_fileno(file))==0;
#else
    ok=ok && fsync(fileno(file))==0;
#endif
    ok=std::fclose(file)==0 && ok;
    if(!ok)return Status::IoError;
#ifdef _WIN32
    return MoveFileExA(temp.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)?Status::Ok:Status::IoError;
#else
    return std::rename(temp.c_str(),path.c_str())==0?Status::Ok:Status::IoError;
#endif
}
}
#endif
