#include "pc/photos.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <new>
#include <string>
extern void check(bool,const char *);
namespace {
// Original 2x2 color fixtures encoded by Pillow for these tests; no camera input.
std::string baseline_jpeg() {
    static constexpr unsigned char bytes[]={
        255,216,255,224,0,16,74,70,73,70,0,1,1,0,0,1,0,1,0,0,255,219,0,67,0,6,4,5,6,5,4,6,
        6,5,6,7,7,6,8,10,16,10,10,9,9,10,20,14,15,12,16,23,20,24,24,23,20,22,22,26,29,37,31,26,
        27,35,28,22,22,32,44,32,35,38,39,41,42,41,25,31,45,48,45,40,48,37,40,41,40,255,219,0,67,1,7,7,
        7,10,8,10,19,10,10,19,40,26,22,26,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,
        40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,255,192,
        0,17,8,0,2,0,2,3,1,34,0,2,17,1,3,17,1,255,196,0,31,0,0,1,5,1,1,1,1,1,1,0,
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
        250,255,218,0,12,3,1,0,2,17,3,17,0,63,0,249,250,138,40,175,166,60,227,255,217
    };
    return std::string(reinterpret_cast<const char *>(bytes),sizeof(bytes));
}
std::string progressive_jpeg() {
    static constexpr unsigned char bytes[]={
        255,216,255,224,0,16,74,70,73,70,0,1,1,0,0,1,0,1,0,0,255,219,0,67,0,6,4,5,6,5,4,6,
        6,5,6,7,7,6,8,10,16,10,10,9,9,10,20,14,15,12,16,23,20,24,24,23,20,22,22,26,29,37,31,26,
        27,35,28,22,22,32,44,32,35,38,39,41,42,41,25,31,45,48,45,40,48,37,40,41,40,255,219,0,67,1,7,7,
        7,10,8,10,19,10,10,19,40,26,22,26,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,
        40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,40,255,194,
        0,17,8,0,2,0,2,3,1,34,0,2,17,1,3,17,1,255,196,0,21,0,1,1,0,0,0,0,0,0,0,0,
        0,0,0,0,0,0,0,7,255,196,0,21,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,4,5,255,
        218,0,12,3,1,0,2,16,3,16,0,0,1,159,10,102,255,196,0,20,16,1,0,0,0,0,0,0,0,0,0,0,
        0,0,0,0,0,0,255,218,0,8,1,1,0,1,5,2,127,255,196,0,20,17,1,0,0,0,0,0,0,0,0,0,
        0,0,0,0,0,0,0,255,218,0,8,1,3,1,1,63,1,127,255,196,0,20,17,1,0,0,0,0,0,0,0,0,
        0,0,0,0,0,0,0,0,255,218,0,8,1,2,1,1,63,1,127,255,196,0,20,16,1,0,0,0,0,0,0,0,
        0,0,0,0,0,0,0,0,0,255,218,0,8,1,1,0,6,63,2,127,255,196,0,20,16,1,0,0,0,0,0,0,
        0,0,0,0,0,0,0,0,0,0,255,218,0,8,1,1,0,1,63,33,127,255,218,0,12,3,1,0,2,0,3,0,
        0,0,16,247,255,196,0,20,17,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,218,0,8,1,3,
        1,1,63,16,127,255,196,0,20,17,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,218,0,8,1,
        2,1,1,63,16,127,255,196,0,20,16,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,218,0,8,
        1,1,0,1,63,16,127,255,217
    };
    return std::string(reinterpret_cast<const char *>(bytes),sizeof(bytes));
}
struct MemoryPhotos final:pc::PhotoStore {
    std::array<std::string,2> catalogs;
    std::array<std::string,object_slots> objects;
    std::array<bool,2> catalog_exists{};
    std::array<bool,object_slots> object_exists{};
    bool fail_object=false,torn_object=false,fail_catalog=false,torn_catalog=false,catalog_ack_lost=false,fail_remove=false,short_read=false;
    bool allocation_fail_read=false,allocation_fail_after_catalog=false;
    int unreadable_catalog=-1;
    unsigned writes=0,removes=0;
    pc::Status ready() const override {return pc::Status::Ok;}
    pc::Status read(pc::PhotoRecord kind,unsigned slot,std::size_t limit,std::string &out) override {
#if defined(__cpp_exceptions)
        if(allocation_fail_read)throw std::bad_alloc();
#endif
        out.clear();bool exists=kind==pc::PhotoRecord::Catalog?catalog_exists.at(slot):object_exists.at(slot);
        if(kind==pc::PhotoRecord::Catalog && int(slot)==unreadable_catalog)return pc::Status::IoError;
        if(!exists)return pc::Status::Unavailable;
        const auto &value=kind==pc::PhotoRecord::Catalog?catalogs.at(slot):objects.at(slot);
        if(value.size()>limit)return pc::Status::Invalid;out=value;return pc::Status::Ok;
    }
    pc::Status read_chunk(unsigned slot,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) override {
        actual=0;if(!object_exists.at(slot))return pc::Status::Unavailable;
        const auto &value=objects.at(slot);if(offset>value.size())return pc::Status::Invalid;
        actual=std::min(count,value.size()-offset);if(short_read && actual)--actual;
        std::copy_n(value.data()+offset,actual,buffer);return pc::Status::Ok;
    }
    pc::Status write(pc::PhotoRecord kind,unsigned slot,std::string_view bytes) override {
        ++writes;
        if(kind==pc::PhotoRecord::Catalog) {
            if(fail_catalog)return pc::Status::IoError;
            catalogs.at(slot)=std::string(bytes.substr(0,torn_catalog?bytes.size()/2:bytes.size()));catalog_exists.at(slot)=true;
#if defined(__cpp_exceptions)
            if(allocation_fail_after_catalog) {allocation_fail_after_catalog=false;throw std::bad_alloc();}
#endif
            return catalog_ack_lost?pc::Status::IoError:pc::Status::Ok;
        }
        if(fail_object)return pc::Status::IoError;
        objects.at(slot)=std::string(bytes.substr(0,torn_object?bytes.size()/2:bytes.size()));object_exists.at(slot)=true;return pc::Status::Ok;
    }
    pc::Status remove(unsigned slot) override {
        ++removes;if(fail_remove)return pc::Status::IoError;
        if(!object_exists.at(slot))return pc::Status::Unavailable;
        objects.at(slot).clear();object_exists.at(slot)=false;return pc::Status::Ok;
    }
    pc::Status size(unsigned slot,std::size_t &bytes) override {bytes=0;if(!object_exists.at(slot))return pc::Status::Unavailable;bytes=objects.at(slot).size();return pc::Status::Ok;}
    unsigned newest() const {
        auto generation=[&](unsigned slot) {uint64_t value=0;for(unsigned i=0;catalog_exists[slot] && catalogs[slot].size()>=16 && i<8;++i)value|=uint64_t(static_cast<unsigned char>(catalogs[slot][8+i]))<<(8*i);return value;};
        return generation(1)>generation(0)?1:0;
    }
};
struct TempPhotos {
    std::filesystem::path path=std::filesystem::temp_directory_path()/("popcalc-photos-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    TempPhotos() {std::filesystem::create_directories(path);}
    ~TempPhotos() {std::error_code error;if(path.parent_path()==std::filesystem::temp_directory_path() && path.filename().string().find("popcalc-photos-")==0)std::filesystem::remove_all(path,error);}
};
void set_generation(std::string &catalog,uint64_t generation) {
    for(unsigned i=0;i<8;++i)catalog[8+i]=char(generation>>(8*i));
    uint32_t crc=0xffffffffu;
    for(std::size_t i=0;i<catalog.size()-4;++i) {
        crc^=static_cast<unsigned char>(catalog[i]);
        for(unsigned bit=0;bit<8;++bit)crc=(crc>>1)^((crc&1)?0xedb88320u:0u);
    }
    crc=~crc;for(unsigned i=0;i<4;++i)catalog[catalog.size()-4+i]=char(crc>>(8*i));
}
}
void run_phase27_media_tests() {
    using namespace pc;
    const auto image=baseline_jpeg(),progressive=progressive_jpeg();
    {
        UnavailablePhotoStore backend;PhotoRepository photos(backend);PhotoCatalog catalog;PhotoCapacity capacity;uint32_t id=99;std::string bytes="prior data";
        check(photos.list(catalog)==Status::Unavailable && catalog.count==0,"photo embedded backend is explicitly unavailable");
        check(photos.store(image,id)==Status::Unavailable && id==0,"photo unavailable storage cannot pretend to save");
        check(photos.read(1,bytes)==Status::Unavailable && bytes.empty(),"unavailable photo read exposes no prior output");
        check(photos.capacity(capacity)==Status::Unavailable,"unavailable photo capacity is not fabricated");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;PhotoCapacity capacity;PhotoInfo info;
        check(photos.list(catalog)==Status::Ok && catalog.count==0 && backend.catalog_exists[0] && !photos.recovery_required(),"new empty photo directory commits healthy empty recovery catalog before objects");
        check(photos.import_jpeg(image,info)==Status::Ok && info.id==1 && info.name=="photo-00000001.jpg" && info.width==2 && info.height==2 && info.bytes==image.size(),"real baseline JPEG bytes import with bounded metadata");
        check(photos.list(catalog)==Status::Ok && catalog.count==1 && catalog.entries[0].crc32==info.crc32 && catalog.used_bytes==image.size(),"photo catalog preserves imported bytes and checksum");
        check(photos.capacity(capacity)==Status::Ok && capacity.files==1 && capacity.capacity_bytes==48ull*1024*1024 && capacity.used_bytes==image.size(),"photo capacity is explicit software quota");
        check(photos.verify(info.id)==Status::Ok && photos.verify(info.name)==Status::Ok,"photo streamed CRC verification supports id and safe name lookup");
        std::string output;check(photos.read(info.id,output)==Status::Ok && output==image,"photo full read matches actual JPEG byte for byte");
        std::array<char,31> chunk;std::string streamed;std::size_t actual=0;
        for(std::size_t offset=0;offset<image.size();offset+=actual) {auto status=photos.read_chunk(info.name,offset,chunk.data(),chunk.size(),actual);if(status!=Status::Ok || !actual)break;streamed.append(chunk.data(),actual);}
        check(streamed==image,"photo export streams bounded chunks without full image allocation");
        chunk.fill('x');check(photos.read_chunk(info.id,image.size(),chunk.data(),chunk.size(),actual)==Status::Ok && actual==0,"photo EOF reports zero initialized bytes");
        chunk.fill('x');check(photos.read_chunk(info.id,image.size()+1,chunk.data(),chunk.size(),actual)==Status::Invalid && actual==0 && chunk[0]==0,"photo offset outside object rejected without stale buffer data");
        check(photos.read_chunk(info.id,0,nullptr,1,actual)==Status::Invalid && actual==0,"photo null output cannot expose memory");
        check(photos.read_chunk(info.id,0,chunk.data(),65537,actual)==Status::Invalid && actual==0,"photo chunk size has fixed upper bound");
        for(const char *name:{"../outside.jpg","C:\\secret.jpg","/etc/passwd","photo-00000001.jpg/../x","photo-00000001.jpg.pending","PHOTO-00000001.jpg"}) {
            check(photos.verify(name)==Status::Invalid && photos.erase(name)==Status::Invalid,"photo user names only select exact committed generated identifiers");
        }
        uint32_t id=0;check(photos.store(progressive,id)==Status::Ok && id==2,"structurally valid progressive JPEG accepted");
        PhotoRepository restarted(backend);check(restarted.list(catalog)==Status::Ok && catalog.count==2 && restarted.verify(1)==Status::Ok,"photo restart restores catalog and original immutable object");
        check(restarted.erase(info.name)==Status::Ok && restarted.list(catalog)==Status::Ok && catalog.count==1 && restarted.verify(info.id)==Status::Invalid,"photo deletion commits catalog change before garbage collection");
        check(restarted.verify(2)==Status::Ok,"photo deletion preserves unrelated valid data");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);uint32_t id=0;PhotoCatalog catalog;photos.list(catalog);
        const auto writes=backend.writes;bool rejected=true;
        for(std::size_t size=0;size<image.size();++size)if(photos.store(std::string_view(image).substr(0,size),id)!=Status::Invalid || id!=0) {rejected=false;break;}
        check(rejected && backend.writes==writes,"every truncated baseline JPEG prefix rejected before object write");
        for(auto bad:{std::string("not a JPEG"),image+"trailing data",std::string("\xff\xd8\xff\xd9",4),std::string(2*1024*1024+1,'x')})check(photos.store(bad,id)==Status::Invalid,"malformed or oversized photo data rejected");
        auto bad=image;bad[1]=0;check(photos.store(bad,id)==Status::Invalid,"JPEG start marker must be exact");
        bad=image;auto at=bad.find(std::string("\xff\xc0",2));bad[at+4]=12;check(photos.store(bad,id)==Status::Invalid,"unsupported JPEG sample precision is explicit");
        bad=image;bad[at+5]=127;bad[at+6]=char(255);check(photos.store(bad,id)==Status::Invalid,"JPEG oversized dimension rejected independently of compressed size");
        bad=image;bad[at+2]=char(255);bad[at+3]=char(255);check(photos.store(bad,id)==Status::Invalid,"JPEG segment length cannot escape supplied bytes");
        bad=image;bad[at+12]=3;check(photos.store(bad,id)==Status::Invalid,"JPEG cannot reference an undefined quantization table");
        bad=image;auto scan=bad.find(std::string("\xff\xda",2));bad[scan+6]=char(0x33);check(photos.store(bad,id)==Status::Invalid,"JPEG cannot reference undefined DC and AC Huffman tables");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend,PhotoLimits{2,2*1024*1024,uint64_t(image.size())});uint32_t id=0;
        check(photos.store(image,id)==Status::Ok && photos.store(image,id)==Status::Blocked && id==0,"photo byte quota is enforced without deleting existing data");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend,PhotoLimits{1,2*1024*1024,48ull*1024*1024});uint32_t id=0;
        check(photos.store(image,id)==Status::Ok && photos.store(image,id)==Status::Blocked,"photo file-count limit is enforced");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend,PhotoLimits{65,2*1024*1024,48ull*1024*1024});PhotoCatalog catalog;
        check(photos.list(catalog)==Status::Invalid && backend.writes==0,"invalid photo configuration never writes metadata");
    }
    {
        MemoryPhotos backend;backend.torn_catalog=true;PhotoRepository photos(backend);PhotoCatalog catalog;
        check(photos.list(catalog)==Status::IoError && !backend.object_exists[0],"new empty catalog must pass readback before any object write");
    }
#if defined(__cpp_exceptions)
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;backend.allocation_fail_read=true;
        check(photos.list(catalog)==Status::Unavailable && catalog.count==0,"photo allocation failure returns status without throwing into worker");
        backend.allocation_fail_read=false;check(photos.list(catalog)==Status::Ok && catalog.count==0,"photo repository can retry after allocation pressure clears");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);backend.allocation_fail_after_catalog=true;
        check(photos.store(progressive,id)==Status::Unavailable && id==0,"allocation failure after durable commit is explicit and invalidates cached catalog");
        check(photos.list(catalog)==Status::Ok && catalog.count==2 && photos.verify(1)==Status::Ok && photos.verify(2)==Status::Ok,"post-commit allocation failure reloads committed generation before reuse");
    }
#endif
    for(bool torn:{false,true}) {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t first=0,second=0;photos.store(image,first);
        backend.fail_object=!torn;backend.torn_object=torn;
        check(photos.store(progressive,second)!=Status::Ok && second==0,"failed or torn object write cannot publish a photo");
        PhotoRepository restarted(backend);check(restarted.list(catalog)==Status::Ok && catalog.count==1 && restarted.verify(first)==Status::Ok,"object write failure preserves committed prior catalog and JPEG");
    }
    for(bool torn:{false,true}) {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t first=0,second=0;photos.store(image,first);
        backend.fail_catalog=!torn;backend.torn_catalog=torn;
        check(photos.store(progressive,second)!=Status::Ok && second==0,"failed or torn catalog write has no fabricated successful save");
        PhotoRepository restarted(backend);check(restarted.list(catalog)==Status::Ok && catalog.count==1 && restarted.verify(first)==Status::Ok,"catalog interruption falls back without losing prior valid photo");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t first=0,id=0;photos.store(image,first);backend.catalog_ack_lost=true;
        check(photos.store(progressive,id)==Status::IoError && id==0,"uncertain catalog write acknowledgement is reported explicitly");
        backend.catalog_ack_lost=false;PhotoRepository restarted(backend);
        check(restarted.list(catalog)==Status::Ok && catalog.count==2 && restarted.verify(1)==Status::Ok && restarted.verify(2)==Status::Ok,"completed but unacknowledged commit recovers without rollback or duplicate rewrite");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);photos.store(progressive,id);backend.catalogs[backend.newest()].resize(11);
        PhotoRepository restarted(backend);check(restarted.list(catalog)==Status::Ok && catalog.count==1 && restarted.verify(1)==Status::Ok && restarted.recovery_required(),"corrupt newest catalog selects older generation in explicit degraded read-only mode");
        check(backend.object_exists[0] && backend.object_exists[1],"catalog fallback does not destructively format orphan data");
        const auto objects=backend.objects;const auto catalogs=backend.catalogs;const auto writes=backend.writes,removes=backend.removes;
        id=99;check(restarted.store(image,id)==Status::Blocked && id==0 && restarted.erase(1)==Status::Blocked && restarted.last_error().find("read-only")!=std::string::npos,"degraded fallback blocks all imports and deletes before identity or slot reuse");
        check(backend.objects==objects && backend.catalogs==catalogs && backend.writes==writes && backend.removes==removes,"degraded mutation attempts preserve orphan and catalog bytes bit for bit");
        std::string recovered;check(restarted.read(1,recovered)==Status::Ok && recovered==image,"degraded repository still exports verified older-generation JPEG");
    }
    for(bool missing:{false,true}) {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);photos.store(progressive,id);
        if(missing)backend.catalog_exists[1-backend.newest()]=false;
        else backend.unreadable_catalog=int(backend.newest());
        const auto objects=backend.objects;const auto catalogs=backend.catalogs;const auto writes=backend.writes,removes=backend.removes;
        PhotoRepository restarted(backend);
        check(restarted.list(catalog)==Status::Ok && restarted.recovery_required() && restarted.last_error().find("recovery required")!=std::string::npos,"unreadable or unexpected missing catalog produces explicit read-only recovery status");
        check(restarted.store(image,id)==Status::Blocked && restarted.erase(catalog.entries[0].id)==Status::Blocked && backend.objects==objects && backend.catalogs==catalogs && backend.writes==writes && backend.removes==removes,"degraded unreadable or missing history cannot overwrite unseen records");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);photos.store(progressive,id);set_generation(backend.catalogs[1-backend.newest()],1);
        PhotoRepository restarted(backend);
        check(restarted.list(catalog)==Status::Ok && restarted.recovery_required() && restarted.store(image,id)==Status::Blocked,"nonconsecutive valid generations require explicit recovery before mutation");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);backend.catalogs[0]="damaged";backend.catalogs[1]="damaged";auto saved=backend.objects;auto writes=backend.writes;
        PhotoRepository restarted(backend);check(restarted.list(catalog)==Status::Invalid && backend.writes==writes && backend.objects==saved,"both damaged catalogs block startup writes and preserve all object bytes");
    }
    {
        MemoryPhotos backend;backend.object_exists[4]=true;backend.objects[4]=image;PhotoRepository photos(backend);PhotoCatalog catalog;
        check(photos.list(catalog)==Status::Invalid && backend.writes==0 && backend.objects[4]==image,"objects without catalog are preserved rather than silently formatted");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;photos.store(image,id);photos.store(progressive,id);backend.objects[0][backend.objects[0].size()-5]^=1;
        std::string out="unrelated prior bytes";
        check(photos.verify(1)==Status::Invalid && photos.read(1,out)==Status::Invalid && out.empty(),"corrupt JPEG object fails streamed CRC and full read exposes no data");
        check(photos.list(catalog)==Status::Ok && catalog.count==2 && photos.verify(2)==Status::Ok,"individual object corruption does not block unrelated photos");
        backend.short_read=true;std::array<char,16> buffer;buffer.fill('s');std::size_t actual=99;
        check(photos.read_chunk(2,0,buffer.data(),buffer.size(),actual)==Status::IoError && actual==0 && std::all_of(buffer.begin(),buffer.end(),[](char c){return c==0;}),"short backend read never returns uninitialized or stale buffer bytes");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);uint32_t id=0;photos.store(image,id);backend.fail_remove=true;
        check(photos.erase(id)==Status::Ok && photos.cleanup_pending(),"committed delete stays successful when later orphan cleanup fails");
    }
    {
        MemoryPhotos backend;PhotoRepository photos(backend);PhotoCatalog catalog;uint32_t id=0;
        for(unsigned i=0;i<64;++i)check(photos.store(image,id)==Status::Ok,"bounded gallery accepts each of 64 photos");
        check(photos.store(image,id)==Status::Blocked && photos.list(catalog)==Status::Ok && catalog.count==64,"gallery refuses a 65th entry without overrun");
        bool stable=true;
        for(unsigned i=0;i<80;++i) {if(photos.erase(catalog.entries[0].id)!=Status::Ok || photos.store(image,id)!=Status::Ok || photos.list(catalog)!=Status::Ok || catalog.count!=64) {stable=false;break;}}
        check(stable && photos.verify(catalog.entries[63].id)==Status::Ok,"repeated delete/import safely reuses only unreferenced transaction slots");
    }
    {
        TempPhotos temp;uint32_t id=0;
        {
            FilePhotoStore backend(temp.path.string());PhotoRepository photos(backend);PhotoInfo info;
            check(backend.ready()==Status::Ok && photos.import_jpeg(image,info)==Status::Ok,"actual host photo file backend commits real JPEG bytes");id=info.id;
            FilePhotoStore competing(temp.path.string());check(competing.ready()!=Status::Ok,"second process-owner backend cannot concurrently mutate repository");
            std::ofstream(temp.path/"unrelated-user-file.txt")<<"leave untouched";
        }
        {
            FilePhotoStore backend(temp.path.string());PhotoRepository photos(backend);std::string out;
            check(photos.read(id,out)==Status::Ok && out==image,"actual host files survive backend destruction and restart");
            check(photos.erase(id)==Status::Ok && std::filesystem::exists(temp.path/"unrelated-user-file.txt"),"photo cleanup never deletes unrelated directory files");
        }
        std::error_code error;auto outside=temp.path/"outside.jpg";std::ofstream(outside,std::ios::binary)<<image;
        auto link=temp.path/"object-12.jpg";std::filesystem::create_symlink(outside,link,error);
        if(!error) {
            FilePhotoStore backend(temp.path.string());std::string bytes;
            check(backend.write(PhotoRecord::Object,12,image)==Status::Invalid && backend.read(PhotoRecord::Object,12,2048,bytes)==Status::Invalid && backend.remove(12)==Status::Invalid,"actual host backend rejects object symlinks for read/write/delete");
            check(std::filesystem::file_size(outside)==image.size(),"symlink refusal preserves target file");
        }
    }
}
std::string phase27_test_jpeg() {return baseline_jpeg();}
