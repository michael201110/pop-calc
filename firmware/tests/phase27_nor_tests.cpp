#include "pc/nor_photos.hpp"
#include <algorithm>
#include <array>
#include <cstring>
#include <iostream>
#include <vector>
extern void check(bool,const char *);
extern std::string phase27_test_jpeg();
namespace {
constexpr uint32_t base=0x01001000,volume_bytes=1024*1024;
struct Nor final:pc::PhotoNorDevice {
    std::vector<unsigned char> data=std::vector<unsigned char>(volume_bytes,255);
    bool external=true,powered=true,bad_range=false;
    int remaining=-1;
    unsigned mutations=0;
    bool identified_external() const override {return external;}
    uint32_t bytes() const override {return 64u*1024*1024;}
    bool bounds(uint32_t a,std::size_t n) {
        bool ok=a>=base && a<base+volume_bytes && n<=base+volume_bytes-a;
        if(!ok)bad_range=true;return ok;
    }
    pc::Status read(uint32_t a,void *p,std::size_t n) override {
        if(!powered || !bounds(a,n))return pc::Status::IoError;
        std::memcpy(p,data.data()+a-base,n);return pc::Status::Ok;
    }
    pc::Status program(uint32_t a,const void *p,std::size_t n) override {
        if(!powered || !bounds(a,n))return pc::Status::IoError;
        ++mutations;bool tear=remaining==0;if(remaining>0)--remaining;
        auto count=tear?n/2:n;auto input=static_cast<const unsigned char *>(p);
        for(std::size_t i=0;i<count;++i) {
            auto &old=data[a-base+i];if((old&input[i])!=input[i])return pc::Status::IoError;
            old&=input[i];
        }
        if(tear) {powered=false;return pc::Status::IoError;}
        return pc::Status::Ok;
    }
    pc::Status erase(uint32_t a,std::size_t n) override {
        if(!powered || !bounds(a,n) || a%4096 || n!=4096)return pc::Status::IoError;
        ++mutations;bool tear=remaining==0;if(remaining>0)--remaining;
        std::fill_n(data.begin()+(a-base),tear?n/2:n,255);
        if(tear) {powered=false;return pc::Status::IoError;}
        return pc::Status::Ok;
    }
    pc::Status sync() override {return powered?pc::Status::Ok:pc::Status::IoError;}
};
}
void run_phase27_nor_tests() {
    using namespace pc;Nor device;
    {
        NorPhotoStore empty(device,{base,volume_bytes,true});
        check(empty.mount()==Status::IoError && device.mutations==0,"blank NOR mount reads only and never auto-formats");
        check(empty.format("yes")==Status::Blocked && device.mutations==0,"generic confirmation cannot erase a volume");
        check(empty.format("ERASE EXTERNAL PHOTO VOLUME")==Status::Ok,"explicit isolated-fixture volume format succeeds");
        check(empty.mount()==Status::Ok,"new NOR filesystem mounts read-only by default");
        auto writes=device.mutations;
        check(empty.write(PhotoRecord::Catalog,0,"no")==Status::Blocked && empty.remove(0)==Status::Blocked && device.mutations==writes,"read-only mount cannot create or remove records");
        check(empty.format("ERASE EXTERNAL PHOTO VOLUME")==Status::Blocked,"mounted volume cannot be reformatted");
        check(empty.unmount()==Status::Ok && empty.mount(true)==Status::Ok,"explicit qualified write mount enabled separately");
        check(empty.write(PhotoRecord::Object,0,"old")==Status::Ok && empty.write(PhotoRecord::Object,0,"new")==Status::Ok,"filesystem atomic rename replaces existing records");
        std::string value;check(empty.read(PhotoRecord::Object,0,10,value)==Status::Ok && value=="new","atomic replacement returns committed bytes");
        std::array<char,8> bytes{};std::size_t actual=99;
        check(empty.read_chunk(0,1,bytes.data(),bytes.size(),actual)==Status::Ok && actual==2 && std::string(bytes.data(),actual)=="ew" && bytes[2]==0,"bounded chunk returns actual data and clears unused bytes");
        check(empty.write(PhotoRecord::Object,66,"x")==Status::Invalid && empty.read_chunk(0,99,bytes.data(),bytes.size(),actual)==Status::Invalid && actual==0,"invalid slots and offsets fail without exposure");
        check(empty.unmount()==Status::Ok && empty.format("ERASE EXTERNAL PHOTO VOLUME")==Status::Ok && empty.mount(true)==Status::Ok,"fixture explicitly resets test volume before repository checks");
        PhotoRepository repository(empty,PhotoLimits{64,2*1024*1024,256*1024});PhotoInfo info;
        check(repository.import_jpeg(phase27_test_jpeg(),info)==Status::Ok && info.id==1 && repository.verify(1)==Status::Ok,"real shared repository stores and verifies JPEG on native LittleFS core");
    }
    check(!device.bad_range,"all filesystem addresses stay inside explicit high-address region");
    {
        NorPhotoStore readonly(device,{base,volume_bytes,false});
        check(readonly.mount(true)==Status::Blocked && readonly.mount()==Status::Ok,"unapproved region cannot enable filesystem writes");
        PhotoRepository repository(readonly,PhotoLimits{64,2*1024*1024,256*1024});PhotoCatalog list;
        check(repository.list(list)==Status::Ok && list.count==1 && repository.verify(1)==Status::Ok,"restart mounts existing JPEG/catalog without formatting");
    }
    device.external=false;
    {NorPhotoStore boot(device,{base,volume_bytes,true});check(boot.mount()==Status::Invalid && boot.format("ERASE EXTERNAL PHOTO VOLUME")==Status::Invalid,"boot or unidentified device is rejected before any storage operation");}
    device.external=true;
    {NorPhotoStore overflow(device,{0xfffff000,volume_bytes,true});check(overflow.mount()==Status::Invalid,"overflowing storage region is rejected");}
    auto baseline=device.data;
    {
        Nor full;full.data=baseline;NorPhotoStore store(full,{base,volume_bytes,true});
        check(store.mount(true)==Status::Ok,"capacity test mounts committed data");
        check(store.write(PhotoRecord::Object,65,std::string(volume_bytes,'x'))==Status::IoError && store.last_filesystem_error()==LFS_ERR_NOSPC,"full NOR filesystem reports no-space without crashing");
        check(store.write(PhotoRecord::Object,64,"after-full")==Status::Ok,"failed oversized temporary file does not strand remaining capacity");
        PhotoRepository repository(store,PhotoLimits{64,2*1024*1024,256*1024});
        check(repository.verify(1)==Status::Ok,"storage exhaustion preserves committed JPEG");
    }
    {
        Nor corrupt;std::fill(corrupt.data.begin(),corrupt.data.end(),0);auto before=corrupt.data;
        NorPhotoStore store(corrupt,{base,volume_bytes,true});
        check(store.mount(true)==Status::IoError && corrupt.mutations==0 && corrupt.data==before,"corrupt volume fails closed without formatting or metadata writes");
    }
    unsigned transitions=0;
    {
        Nor probe;probe.data=baseline;NorPhotoStore store(probe,{base,volume_bytes,true});
        check(store.mount(true)==Status::Ok,"fault-injection baseline mounts");
        PhotoRepository repository(store,PhotoLimits{64,2*1024*1024,256*1024});PhotoInfo info;
        auto before=probe.mutations;check(repository.import_jpeg(phase27_test_jpeg(),info)==Status::Ok && info.id==2,"second JPEG import provides real operation trace");
        transitions=probe.mutations-before;
    }
    check(transitions>0 && transitions<200,"bounded erase/program fault trace measured from actual filesystem");
    for(unsigned cut=0;cut<transitions;++cut) {
        Nor broken;broken.data=baseline;
        {
            NorPhotoStore store(broken,{base,volume_bytes,true});
            check(store.mount(true)==Status::Ok,"power-cut case begins from committed filesystem");
            PhotoRepository repository(store,PhotoLimits{64,2*1024*1024,256*1024});PhotoInfo info;
            broken.remaining=int(cut);
            check(repository.import_jpeg(phase27_test_jpeg(),info)!=Status::Ok,"torn erase/program operation returns failure");
        }
        broken.powered=true;broken.remaining=-1;auto writes=broken.mutations;
        NorPhotoStore recovered(broken,{base,volume_bytes,false});
        check(recovered.mount()==Status::Ok && broken.mutations==writes,"power-cut recovery mounts without repairs or formatting writes");
        PhotoRepository repository(recovered,PhotoLimits{64,2*1024*1024,256*1024});PhotoCatalog list;
        check(repository.list(list)==Status::Ok && list.count>=1 && list.count<=2 && repository.verify(1)==Status::Ok,"every torn filesystem transition preserves the original JPEG and a valid catalog");
        check(!broken.bad_range,"torn operations never escape approved storage region");
    }
    std::cout << "LittleFS simulated NOR: " << transitions << " torn erase/program positions; store=" << sizeof(NorPhotoStore) << " bytes. No physical flash execution\n";
}
