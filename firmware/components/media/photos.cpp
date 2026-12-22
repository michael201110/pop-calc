#include "pc/photos.hpp"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <limits>
#include <new>

namespace pc {
#if defined(__cpp_exceptions)
#define PC_PHOTO_TRY try
#define PC_PHOTO_OOM(...) catch(const std::bad_alloc &) {loaded_=false;error_.clear();__VA_ARGS__;return Status::Unavailable;}
#else
#define PC_PHOTO_TRY
#define PC_PHOTO_OOM(...)
#endif
namespace {
uint32_t crc_update(uint32_t crc,std::string_view bytes) {
    for(unsigned char byte:bytes) {
        crc^=byte;
        for(unsigned bit=0;bit<8;++bit)crc=(crc>>1)^((crc&1)?0xedb88320u:0u);
    }
    return crc;
}
uint32_t checksum(std::string_view bytes) {return ~crc_update(0xffffffffu,bytes);}
void put(std::string &out,uint64_t value,unsigned count) {for(unsigned i=0;i<count;++i)out+=char(value>>(8*i));}
bool take(std::string_view bytes,std::size_t &cursor,uint64_t &value,unsigned count) {
    if(cursor>bytes.size() || count>bytes.size()-cursor)return false;
    value=0;for(unsigned i=0;i<count;++i)value|=uint64_t(static_cast<unsigned char>(bytes[cursor++]))<<(8*i);
    return true;
}
std::string filename(uint32_t id) {char name[24];std::snprintf(name,sizeof(name),"photo-%08x.jpg",unsigned(id));return name;}
// Structural validation of a bounded 8-bit baseline/progressive JPEG.
// This is not an entropy decoder, image authenticity check or decoder sandbox.
bool jpeg(std::string_view bytes,uint32_t &width,uint32_t &height) {
    auto u=[&](std::size_t i){return static_cast<unsigned char>(bytes[i]);};
    if(bytes.size()<4 || u(0)!=255 || u(1)!=216)return false;
    std::size_t p=2;unsigned segments=0,components=0;bool frame=false,scan=false,dqt=false,dht=false,progressive=false;
    std::array<bool,256> ids{};
    std::array<unsigned,256> component_quantizer{};
    std::array<bool,4> quantizers{},dc_tables{},ac_tables{};
    while(p<bytes.size() && ++segments<=4096) {
        if(u(p++)!=255)return false;
        while(p<bytes.size() && u(p)==255)++p;
        if(p>=bytes.size())return false;
        unsigned marker=u(p++);
        if(marker==217)return frame && scan && dqt && dht && p==bytes.size();
        if(marker==0 || marker==216 || marker==1 || (marker>=208 && marker<=215))return false;
        if(p+2>bytes.size())return false;
        unsigned length=(u(p)<<8)|u(p+1);
        if(length<2 || length>bytes.size()-p)return false;
        const std::size_t begin=p+2,end=p+length;
        if(marker>=192 && marker<=207 && marker!=196 && marker!=200 && marker!=204) {
            if((marker!=192 && marker!=194) || frame || length<8)return false;
            if(u(begin)!=8)return false;
            height=(u(begin+1)<<8)|u(begin+2);width=(u(begin+3)<<8)|u(begin+4);components=u(begin+5);
            if(!width || !height || width>8192 || height>8192 || uint64_t(width)*height>16ull*1024*1024 || (components!=1 && components!=3) || length!=8+3*components)return false;
            for(unsigned i=0;i<components;++i) {
                auto at=begin+6+3*i;unsigned id=u(at),sampling=u(at+1);
                if(ids[id] || !(sampling>>4) || (sampling>>4)>4 || !(sampling&15) || (sampling&15)>4 || u(at+2)>3)return false;
                ids[id]=true;
                component_quantizer[id]=u(at+2);
            }
            frame=true;progressive=marker==194;
        } else if(marker==219) {
            if(begin==end)return false;
            std::size_t q=begin;
            while(q<end) {
                unsigned info=u(q++),n=(info>>4)?128:64;
                if((info>>4)>1 || (info&15)>3 || n>end-q)return false;
                q+=n;quantizers[info&15]=true;
            }
            dqt=true;
        } else if(marker==196) {
            if(begin==end)return false;
            std::size_t q=begin;
            while(q<end) {
                unsigned info=u(q++),symbols=0;
                if((info>>4)>1 || (info&15)>3 || end-q<16)return false;
                int available=1;
                for(unsigned i=0;i<16;++i) {auto count=u(q++);symbols+=count;available=available*2-int(count);if(available<0)return false;}
                if(symbols>256 || symbols>end-q)return false;
                q+=symbols;
                if(info>>4)ac_tables[info&15]=true;
                else dc_tables[info&15]=true;
            }
            dht=true;
        } else if(marker==218) {
            if(!frame || !dqt || !dht || length<6)return false;
            unsigned count=u(begin);
            if(!count || count>components || length!=6+2*count)return false;
            std::array<bool,256> seen{};
            for(unsigned i=0;i<count;++i) {
                unsigned id=u(begin+1+2*i),table=u(begin+2+2*i);
                if(!ids[id] || seen[id] || (table>>4)>3 || (table&15)>3)return false;
                if(!quantizers[component_quantizer[id]])return false;
                seen[id]=true;
            }
            unsigned start=u(end-3),finish=u(end-2),approx=u(end-1);
            if(!progressive) {if(start!=0 || finish!=63 || approx!=0)return false;}
            else if(start>finish || finish>63 || (start==0 && finish!=0) || (start>0 && count!=1) || (approx>>4)>13 || (approx&15)>13)return false;
            for(unsigned i=0;i<count;++i) {
                const unsigned table=u(begin+2+2*i);
                // Baseline uses both Huffman tables. Progressive DC refinement
                // uses raw correction bits; AC scans use only the AC table.
                if(!progressive && (!dc_tables[table>>4] || !ac_tables[table&15]))return false;
                if(progressive && start==0 && (approx>>4)==0 && !dc_tables[table>>4])return false;
                if(progressive && start>0 && !ac_tables[table&15])return false;
            }
            p=end;std::size_t entropy=p;
            while(p<bytes.size()) {
                if(u(p)!=255) {++p;continue;}
                std::size_t mark=p;while(p<bytes.size() && u(p)==255)++p;
                if(p>=bytes.size())return false;
                if(u(p)==0 || (u(p)>=208 && u(p)<=215)) {++p;continue;}
                if(mark==entropy)return false;
                p=mark;break;
            }
            if(p>=bytes.size())return false;
            scan=true;continue;
        } else if(marker==204 || marker==200)return false; // unsupported coding extensions
        p=end;
    }
    return false;
}
}
std::string PhotoRepository::encode(const Manifest &manifest) const {
    std::string bytes="POPCPH01";put(bytes,manifest.generation,8);put(bytes,manifest.next_id,4);put(bytes,manifest.count,2);
    for(std::size_t i=0;i<manifest.count;++i) {
        const auto &e=manifest.entries[i];put(bytes,e.slot,1);put(bytes,e.info.id,4);put(bytes,e.info.bytes,4);put(bytes,e.info.width,4);put(bytes,e.info.height,4);put(bytes,e.info.crc32,4);
    }
    put(bytes,checksum(bytes),4);return bytes;
}
bool PhotoRepository::decode(std::string_view bytes,Manifest &out) const {
    if(bytes.size()<26 || bytes.substr(0,8)!="POPCPH01")return false;
    uint64_t value=0;std::size_t crc_at=bytes.size()-4,p=crc_at;
    if(!take(bytes,p,value,4) || value!=checksum(bytes.substr(0,crc_at)))return false;
    p=8;
    if(!take(bytes,p,value,8) || !value)return false;
    out.generation=value;
    if(!take(bytes,p,value,4) || !value)return false;
    out.next_id=uint32_t(value);
    if(!take(bytes,p,value,2) || value>limits_.max_files || value>64 || bytes.size()!=26+21*value)return false;
    out.count=std::size_t(value);uint64_t used=0;
    std::array<bool,PhotoStore::object_slots> slots{};
    for(std::size_t i=0;i<out.count;++i) {
        auto &entry=out.entries[i];
        if(!take(bytes,p,value,1) || value>=slots.size() || slots[std::size_t(value)])return false;
        entry.slot=unsigned(value);slots[entry.slot]=true;
        if(!take(bytes,p,value,4) || !value || value>=out.next_id)return false;
        entry.info.id=uint32_t(value);
        for(std::size_t j=0;j<i;++j)if(out.entries[j].info.id==entry.info.id)return false;
        if(!take(bytes,p,value,4) || !value || value>limits_.max_jpeg_bytes)return false;
        entry.info.bytes=uint32_t(value);used+=value;
        if(!take(bytes,p,value,4) || !value || value>8192)return false;
        entry.info.width=uint32_t(value);
        if(!take(bytes,p,value,4) || !value || value>8192 || uint64_t(entry.info.width)*value>16ull*1024*1024)return false;
        entry.info.height=uint32_t(value);
        if(!take(bytes,p,value,4))return false;
        entry.info.crc32=uint32_t(value);entry.info.name=filename(entry.info.id);
    }
    return used<=limits_.capacity_bytes;
}
Status PhotoRepository::open() {
    if(loaded_)return Status::Ok;
    error_.clear();recovery_required_=false;
    if(!limits_.max_files || limits_.max_files>64 || !limits_.max_jpeg_bytes || limits_.max_jpeg_bytes>2*1024*1024 || !limits_.capacity_bytes || limits_.capacity_bytes>48ull*1024*1024) {error_="Invalid photo resource limits";return Status::Invalid;}
    auto ready=store_.ready();if(ready!=Status::Ok) {error_="Photo storage unavailable";return ready;}
    bool missing[2]{};std::string raw[2];valid_={false,false};
    for(unsigned i=0;i<2;++i) {
        auto status=store_.read(PhotoRecord::Catalog,i,PhotoStore::catalog_bytes,raw[i]);missing[i]=status==Status::Unavailable;
        valid_[i]=status==Status::Ok && decode(raw[i],manifests_[i]);
    }
    if(valid_[0] && valid_[1] && manifests_[0].generation==manifests_[1].generation && raw[0]!=raw[1]) {error_="Conflicting photo catalog generations";return Status::Invalid;}
    if(!valid_[0] && !valid_[1]) {
        if(!missing[0] || !missing[1]) {error_="Photo catalogs damaged; no data formatted";return Status::Invalid;}
        for(unsigned i=0;i<PhotoStore::object_slots;++i) {
            std::size_t bytes=0;auto status=store_.size(i,bytes);
            if(status==Status::Ok) {error_="Photo objects exist without a catalog; preserved for recovery";return Status::Invalid;}
            if(status!=Status::Unavailable) {error_="Cannot inspect photo storage";return status;}
        }
        manifests_[0].count=0;manifests_[0].generation=1;manifests_[0].next_id=1;
        const auto expected=encode(manifests_[0]);auto status=store_.write(PhotoRecord::Catalog,0,expected);
        if(status!=Status::Ok) {error_="Empty photo catalog could not be committed";return status;}
        std::string verified;
        if(store_.read(PhotoRecord::Catalog,0,PhotoStore::catalog_bytes,verified)!=Status::Ok || verified!=expected || !decode(verified,manifests_[0])) {error_="Empty photo catalog readback failed; no objects written";return Status::IoError;}
        valid_[0]=true;
    }
    active_=valid_[1] && (!valid_[0] || manifests_[1].generation>manifests_[0].generation)?1:0;
    if(!valid_[0] || !valid_[1]) {
        const auto &selected=manifests_[active_];
        // One missing bank is normal only for a freshly initialized empty
        // generation. Otherwise unseen records must never be reused or removed.
        recovery_required_=!(missing[1-active_] && selected.generation==1 && selected.count==0 && selected.next_id==1);
    } else {
        const auto newer=manifests_[active_].generation,older=manifests_[1-active_].generation;
        recovery_required_=newer==older || newer-older!=1;
    }
    // A physical object slot must keep one immutable identity in both generations.
    if(valid_[0] && valid_[1])for(std::size_t i=0;i<manifests_[0].count;++i)for(std::size_t j=0;j<manifests_[1].count;++j) {
        const auto &a=manifests_[0].entries[i],&b=manifests_[1].entries[j];
        if(a.slot==b.slot && (a.info.id!=b.info.id || a.info.crc32!=b.info.crc32 || a.info.bytes!=b.info.bytes)) {error_="Conflicting photo object references";return Status::Invalid;}
    }
    loaded_=true;
    if(recovery_required_)error_="Photo catalog recovery required; read-only";
    return Status::Ok;
}
void PhotoRepository::cleanup() {
    cleanup_pending_=false;std::array<bool,PhotoStore::object_slots> retained{};
    for(unsigned bank=0;bank<2;++bank)if(valid_[bank])for(std::size_t i=0;i<manifests_[bank].count;++i)retained[manifests_[bank].entries[i].slot]=true;
    for(unsigned slot=0;slot<retained.size();++slot)if(!retained[slot]) {
        auto result=store_.remove(slot);if(result!=Status::Ok && result!=Status::Unavailable)cleanup_pending_=true;
    }
}
Status PhotoRepository::commit(const Manifest &next) {
    unsigned target=1-active_;auto bytes=encode(next);auto result=store_.write(PhotoRecord::Catalog,target,bytes);
    if(result!=Status::Ok) {loaded_=false;error_="Photo catalog commit unconfirmed; data preserved for recovery";return result;}
    std::string check;Manifest validated;
    if(store_.read(PhotoRecord::Catalog,target,PhotoStore::catalog_bytes,check)!=Status::Ok || check!=bytes || !decode(check,validated)) {loaded_=false;error_="Photo catalog verification failed; data preserved";return Status::IoError;}
    manifests_[target]=next;valid_[target]=true;active_=target;cleanup();error_.clear();return Status::Ok;
}
const PhotoRepository::Entry *PhotoRepository::find(uint32_t id) const {for(std::size_t i=0;i<manifests_[active_].count;++i)if(manifests_[active_].entries[i].info.id==id)return &manifests_[active_].entries[i];return nullptr;}
const PhotoRepository::Entry *PhotoRepository::find(std::string_view name) const {for(std::size_t i=0;i<manifests_[active_].count;++i)if(manifests_[active_].entries[i].info.name==name)return &manifests_[active_].entries[i];return nullptr;}
Status PhotoRepository::list(PhotoCatalog &out) PC_PHOTO_TRY {
    out.count=0;out.used_bytes=0;out.capacity_bytes=limits_.capacity_bytes;auto status=open();if(status!=Status::Ok)return status;
    for(std::size_t i=0;i<manifests_[active_].count;++i) {out.entries[i]=manifests_[active_].entries[i].info;out.used_bytes+=out.entries[i].bytes;++out.count;}
    error_=recovery_required_?"Photo catalog recovery required; read-only":"";return Status::Ok;
} PC_PHOTO_OOM(out.count=0;out.used_bytes=0)
Status PhotoRepository::capacity(PhotoCapacity &out) PC_PHOTO_TRY {
    out={};out.capacity_bytes=limits_.capacity_bytes;out.max_files=limits_.max_files;auto status=open();if(status!=Status::Ok)return status;
    out.files=manifests_[active_].count;for(std::size_t i=0;i<out.files;++i)out.used_bytes+=manifests_[active_].entries[i].info.bytes;error_=recovery_required_?"Photo catalog recovery required; read-only":"";return Status::Ok;
} PC_PHOTO_OOM(out={})
Status PhotoRepository::store(std::string_view bytes,uint32_t &id) PC_PHOTO_TRY {
    id=0;auto status=open();if(status!=Status::Ok)return status;
    if(recovery_required_) {error_="Photo catalog recovery required; read-only";return Status::Blocked;}
    uint32_t width=0,height=0;
    if(bytes.empty() || bytes.size()>limits_.max_jpeg_bytes || !jpeg(bytes,width,height)) {error_="Unsupported or malformed JPEG";return Status::Invalid;}
    const auto &current=manifests_[active_];uint64_t used=0;for(std::size_t i=0;i<current.count;++i)used+=current.entries[i].info.bytes;
    if(current.count>=limits_.max_files || bytes.size()>limits_.capacity_bytes || used>limits_.capacity_bytes-bytes.size() || current.next_id==std::numeric_limits<uint32_t>::max() || current.generation==std::numeric_limits<uint64_t>::max()) {error_="Photo capacity or identifier limit reached";return Status::Blocked;}
    std::array<bool,PhotoStore::object_slots> retained{};
    for(unsigned bank=0;bank<2;++bank)if(valid_[bank])for(std::size_t i=0;i<manifests_[bank].count;++i)retained[manifests_[bank].entries[i].slot]=true;
    unsigned slot=0;while(slot<retained.size() && retained[slot])++slot;
    if(slot==retained.size()) {error_="No safe photo transaction slot";return Status::Blocked;}
    status=store_.write(PhotoRecord::Object,slot,bytes);if(status!=Status::Ok) {error_="JPEG object write failed; catalog unchanged";return status;}
    Manifest next=current;auto &entry=next.entries[next.count++];entry.slot=slot;entry.info={next.next_id++,uint32_t(bytes.size()),width,height,checksum(bytes),filename(current.next_id)};++next.generation;
    status=verify_entry(entry);if(status!=Status::Ok) {error_="JPEG object verification failed; catalog unchanged";return status;}
    status=commit(next);if(status==Status::Ok)id=entry.info.id;return status;
} PC_PHOTO_OOM(id=0)
Status PhotoRepository::import_jpeg(std::string_view bytes,PhotoInfo &created) PC_PHOTO_TRY {created={};uint32_t id=0;auto result=store(bytes,id);if(result==Status::Ok)created=find(id)->info;return result;} PC_PHOTO_OOM(created={})
Status PhotoRepository::verify_entry(const Entry &entry) {
    std::size_t bytes=0;auto result=store_.size(entry.slot,bytes);
    if(result!=Status::Ok || bytes!=entry.info.bytes) {error_="JPEG object missing or size changed";return result==Status::Ok?Status::Invalid:result;}
    std::array<char,4096> chunk{};std::size_t offset=0;uint32_t crc=0xffffffffu;
    while(offset<bytes) {
        std::size_t actual=0;auto count=std::min(chunk.size(),bytes-offset);result=store_.read_chunk(entry.slot,offset,chunk.data(),count,actual);
        if(result!=Status::Ok || actual!=count) {error_="JPEG read incomplete";return Status::IoError;}
        crc=crc_update(crc,std::string_view(chunk.data(),actual));offset+=actual;
    }
    if(~crc!=entry.info.crc32) {error_="JPEG integrity check failed";return Status::Invalid;}
    error_=recovery_required_?"Photo catalog recovery required; read-only":"";return Status::Ok;
}
Status PhotoRepository::verify(uint32_t id) PC_PHOTO_TRY {auto status=open();if(status!=Status::Ok)return status;auto entry=find(id);if(!entry) {error_="Photo not found";return Status::Invalid;}return verify_entry(*entry);} PC_PHOTO_OOM()
Status PhotoRepository::verify(std::string_view name) PC_PHOTO_TRY {auto status=open();if(status!=Status::Ok)return status;auto entry=find(name);if(!entry) {error_="Photo not found";return Status::Invalid;}return verify_entry(*entry);} PC_PHOTO_OOM()
Status PhotoRepository::erase(uint32_t id) PC_PHOTO_TRY {
    auto status=open();if(status!=Status::Ok)return status;
    if(recovery_required_) {error_="Photo catalog recovery required; read-only";return Status::Blocked;}
    const auto &current=manifests_[active_];std::size_t index=0;while(index<current.count && current.entries[index].info.id!=id)++index;
    if(index==current.count) {error_="Photo not found";return Status::Invalid;}
    if(current.generation==std::numeric_limits<uint64_t>::max()) {error_="Photo generation limit reached";return Status::Blocked;}
    Manifest next=current;for(std::size_t i=index+1;i<next.count;++i)next.entries[i-1]=next.entries[i];--next.count;++next.generation;return commit(next);
} PC_PHOTO_OOM()
Status PhotoRepository::erase(std::string_view name) PC_PHOTO_TRY {auto status=open();if(status!=Status::Ok)return status;auto entry=find(name);if(!entry) {error_="Photo not found";return Status::Invalid;}return erase(entry->info.id);} PC_PHOTO_OOM()
Status PhotoRepository::read_chunk(uint32_t id,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) PC_PHOTO_TRY {
    actual=0;if(count>65536 || (!buffer && count)) {error_="Invalid photo read buffer";return Status::Invalid;}
    if(buffer) {std::fill_n(buffer,count,char(0));}
    auto status=open();if(status!=Status::Ok)return status;auto entry=find(id);
    if(!entry || offset>entry->info.bytes) {error_="Photo or offset not found";return Status::Invalid;}
    std::size_t size=0;status=store_.size(entry->slot,size);if(status!=Status::Ok || size!=entry->info.bytes) {error_="JPEG object missing or size changed";return status==Status::Ok?Status::Invalid:status;}
    auto requested=std::min(count,std::size_t(entry->info.bytes)-offset);status=store_.read_chunk(entry->slot,offset,buffer,requested,actual);
    if(status!=Status::Ok || actual!=requested) {if(buffer)std::fill_n(buffer,count,char(0));actual=0;error_="JPEG read incomplete";return Status::IoError;}
    error_=recovery_required_?"Photo catalog recovery required; read-only":"";return Status::Ok;
} PC_PHOTO_OOM(actual=0;if(buffer && count<=65536)std::fill_n(buffer,count,char(0)))
Status PhotoRepository::read_chunk(std::string_view name,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) PC_PHOTO_TRY {actual=0;if(count>65536 || (!buffer && count)) {error_="Invalid photo read buffer";return Status::Invalid;}if(buffer)std::fill_n(buffer,count,char(0));auto status=open();if(status!=Status::Ok)return status;auto entry=find(name);if(!entry) {error_="Photo not found";return Status::Invalid;}return read_chunk(entry->info.id,offset,buffer,count,actual);} PC_PHOTO_OOM(actual=0;if(buffer && count<=65536)std::fill_n(buffer,count,char(0)))
Status PhotoRepository::read(uint32_t id,std::string &out) PC_PHOTO_TRY {
    out.clear();auto result=verify(id);if(result!=Status::Ok)return result;auto entry=find(id);result=store_.read(PhotoRecord::Object,entry->slot,limits_.max_jpeg_bytes,out);
    uint32_t width=0,height=0;if(result!=Status::Ok || out.size()!=entry->info.bytes || checksum(out)!=entry->info.crc32 || !jpeg(out,width,height) || width!=entry->info.width || height!=entry->info.height) {out.clear();error_="JPEG validation failed";return result==Status::Ok?Status::Invalid:result;}return Status::Ok;
} PC_PHOTO_OOM(out.clear())
Status PhotoRepository::read(std::string_view name,std::string &out) PC_PHOTO_TRY {out.clear();auto result=open();if(result!=Status::Ok)return result;auto entry=find(name);if(!entry) {error_="Photo not found";return Status::Invalid;}return read(entry->info.id,out);} PC_PHOTO_OOM(out.clear())
#undef PC_PHOTO_TRY
#undef PC_PHOTO_OOM
} // namespace pc
