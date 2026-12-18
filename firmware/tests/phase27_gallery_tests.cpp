#include "pc/runtime.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <condition_variable>
#include <memory>
#include <mutex>
#include <new>
#include <thread>
extern void check(bool,const char *);
std::string phase27_test_jpeg();
namespace {
struct Photos final:pc::PhotoStore {
    std::array<std::string,2> catalogs;
    std::array<std::string,object_slots> objects;
    std::array<bool,2> has_catalog{};
    std::array<bool,object_slots> has_object{};
    std::mutex mutex;std::condition_variable condition;
    bool block_read=false,block_write=false,entered=false,released=false,throw_memory=false;
    unsigned mutations=0;
    pc::Status ready() const override {return pc::Status::Ok;}
    void pause(bool &armed) {
        std::unique_lock<std::mutex> lock(mutex);
        if(!armed)return;
        armed=false;entered=true;condition.notify_all();
        condition.wait(lock,[&]{return released;});
    }
    void arm(bool write=false) {std::lock_guard<std::mutex> lock(mutex);entered=released=false;if(write)block_write=true;else block_read=true;}
    bool wait() {std::unique_lock<std::mutex> lock(mutex);return condition.wait_for(lock,std::chrono::seconds(5),[&]{return entered;});}
    void release() {std::lock_guard<std::mutex> lock(mutex);released=true;condition.notify_all();}
    pc::Status read(pc::PhotoRecord kind,unsigned slot,std::size_t limit,std::string &out) override {
        out.clear();auto &bytes=kind==pc::PhotoRecord::Catalog?catalogs.at(slot):objects.at(slot);
        if(!(kind==pc::PhotoRecord::Catalog?has_catalog.at(slot):has_object.at(slot)))return pc::Status::Unavailable;
        if(bytes.size()>limit)return pc::Status::Invalid;out=bytes;return pc::Status::Ok;
    }
    pc::Status read_chunk(unsigned slot,std::size_t offset,char *buffer,std::size_t count,std::size_t &actual) override {
        actual=0;
#if defined(__cpp_exceptions)
        if(throw_memory){throw_memory=false;throw std::bad_alloc();}
#endif
        pause(block_read);
        if(!has_object.at(slot))return pc::Status::Unavailable;
        auto &bytes=objects.at(slot);if(offset>bytes.size())return pc::Status::Invalid;
        actual=std::min(count,bytes.size()-offset);std::copy_n(bytes.data()+offset,actual,buffer);return pc::Status::Ok;
    }
    pc::Status write(pc::PhotoRecord kind,unsigned slot,std::string_view bytes) override {
        ++mutations;
        if(kind==pc::PhotoRecord::Catalog){catalogs.at(slot)=bytes;has_catalog.at(slot)=true;pause(block_write);}
        else{objects.at(slot)=bytes;has_object.at(slot)=true;}
        return pc::Status::Ok;
    }
    pc::Status remove(unsigned slot) override {++mutations;has_object.at(slot)=false;objects.at(slot).clear();return pc::Status::Ok;}
    pc::Status size(unsigned slot,std::size_t &bytes) override {bytes=0;if(!has_object.at(slot))return pc::Status::Unavailable;bytes=objects.at(slot).size();return pc::Status::Ok;}
};
struct Session final:pc::SessionStore {
    std::array<std::string,2> slots;unsigned writes=0;
    pc::Status read(unsigned i,std::string &out) override {out=slots.at(i);return out.empty()?pc::Status::Unavailable:pc::Status::Ok;}
    pc::Status write(unsigned i,std::string_view bytes) override {++writes;slots.at(i)=bytes;return pc::Status::Ok;}
};
void tap(pc::Runtime &runtime,int reference){runtime.key({reference-1,pc::KeyType::Press});runtime.key({reference-1,pc::KeyType::Release});}
void drain(pc::Runtime &runtime){for(int i=0;i<8&&runtime.storage_pending();++i){runtime.storage_once();runtime.update(i);}check(!runtime.storage_pending(),"photo and session queues drain within bounded service turns");}
bool rejects_memory(std::size_t){return false;}
void wake_count(void *value){++*static_cast<unsigned *>(value);}
}
void run_phase27_gallery_tests(){
    using namespace pc;
    auto backend=std::make_unique<Photos>();auto repository=std::make_unique<PhotoRepository>(*backend);
    uint32_t first=0,second=0;
    check(repository->store(phase27_test_jpeg(),first)==Status::Ok&&repository->store(phase27_test_jpeg(),second)==Status::Ok,"gallery fixtures are real structurally validated JPEG objects");
    Session session;SessionJournal journal(session);
    auto runtime=std::make_unique<Runtime>(true,&journal,false,nullptr,repository.get());runtime->start();
    // The whole entry workflow uses the same 49 physical identities as the device.
    tap(*runtime,8);tap(*runtime,1);tap(*runtime,6);tap(*runtime,25);tap(*runtime,27);
    check(runtime->application().page()==Page::Photos&&runtime->storage_pending(),"physical Apps navigation opens Photos and queues listing");
    check(runtime->json().find("\"photo_count\":0")!=std::string::npos,"queued listing does not fabricate repository results");
    drain(*runtime);
    check(runtime->json().find("\"photo_count\":2")!=std::string::npos&&runtime->json().find("\"photo_completed\":1")!=std::string::npos,"storage completion publishes actual catalog and operation identity");
    for(auto size:{std::array<int,2>{800,480},{1024,600},{1280,720}}){
        Framebuffer incremental,reference;const auto pixels=std::size_t(size[0])*size[1];
        check(incremental.allocate(size[0],size[1],pixels*2)&&reference.allocate(size[0],size[1],pixels*2),"gallery reference framebuffers obey explicit resolution budgets");
        runtime->render(incremental,true);tap(*runtime,28);runtime->render(incremental);
        reference.logical_size(800,480);runtime->application().render(reference);
        check(std::equal(incremental.data(),incremental.data()+pixels,reference.data()),"gallery selection redraw exactly matches independent full-frame rendering at each supported resolution");
        const auto dirty=runtime->dirty_region();
        check(dirty.x>=0&&dirty.y>=0&&dirty.x+dirty.width<=size[0]&&dirty.y+dirty.height<=size[1],"gallery dirty-region delivery remains within physical framebuffer bounds");
        tap(*runtime,26);
    }
    tap(*runtime,48);drain(*runtime);
    check(runtime->json().find("\"photo_preview_visible\":true")!=std::string::npos&&runtime->json().find("\"photo_preview_id\":"+std::to_string(first))!=std::string::npos,"physical EXACT decodes and publishes the selected real JPEG through the storage worker");
    tap(*runtime,5);
    check(runtime->json().find("\"photo_preview_visible\":false")!=std::string::npos&&runtime->json().find("\"photo_delete_pending\":false")!=std::string::npos,"BACK closes the actual image without initiating deletion");
    runtime->command("photo view "+std::to_string(first));backend->arm();
    std::thread stale_view([&]{runtime->storage_once();});bool view_entered=backend->wait();
    if(!view_entered){backend->release();stale_view.join();check(false,"image-view fixture entered storage worker");}
    tap(*runtime,28);backend->release();stale_view.join();runtime->update(80);
    check(runtime->json().find("\"photo_preview_visible\":false")!=std::string::npos&&runtime->json().find("\"photo_selected\":1")!=std::string::npos,"selection change cancels old decoded-image publication instead of replacing the newly selected photo");
    tap(*runtime,26);
    tap(*runtime,27);drain(*runtime);
    check(runtime->application().message()=="Stored JPEG checksum verified","physical equals verifies selected stored object on worker");
    tap(*runtime,5);
    check(runtime->json().find("\"photo_delete_pending\":true")!=std::string::npos&&!runtime->storage_pending(),"physical delete requires confirmation before any storage mutation");
    tap(*runtime,28);tap(*runtime,27);drain(*runtime);
    PhotoCatalog catalog;repository->list(catalog);
    check(catalog.count==2,"navigation cancels pending delete instead of deleting a different selection");
    tap(*runtime,5);tap(*runtime,27);drain(*runtime);repository->list(catalog);
    check(catalog.count==1&&catalog.entries[0].id==first,"confirmed physical delete removes exactly selected stable identity");
    check(runtime->command("photo delete 1")==Status::Invalid&&runtime->command("photo verify 1junk")==Status::Invalid&&runtime->command("photo verify 4294967296")==Status::Invalid,"developer requests cannot bypass confirmation grammar or numeric identity bounds");

    runtime->set_allocation_gate(rejects_memory);
    check(runtime->command("photo list")==Status::Unavailable&&!runtime->storage_pending(),"photo queue allocation refusal returns useful recoverable error");
    runtime->set_allocation_gate(nullptr);
    runtime->command("photo list");runtime->cancel();
    check(!runtime->storage_pending()&&!runtime->storage_once(),"cancel before worker claim removes pending operation safely");

    // A deliberately stalled store proves that input/state stay on the UI owner.
    runtime->command("photo verify "+std::to_string(first));backend->arm();
    std::thread slow([&]{runtime->storage_once();});bool entered=backend->wait();
    if(!entered){backend->release();slow.join();check(false,"blocking photo fixture entered worker");}
    check(runtime->command("photo list")==Status::Blocked,"one bounded photo slot rejects overlapping requests");
    check(runtime->request_save()==Status::Ok&&!runtime->storage_once()&&session.writes==0,"second service caller cannot overlap photo IO with session writes");
    tap(*runtime,1);tap(*runtime,40);tap(*runtime,30);
    check(runtime->application().page()==Page::Home&&!runtime->application().expression().empty(),"ordinary physical input completes while photo IO remains stalled");
    backend->release();slow.join();runtime->update(100);drain(*runtime);
    check(runtime->application().page()==Page::Home&&runtime->application().message()!="Stored JPEG checksum verified","late photo completion cannot overwrite the new application state");

    runtime->command("photos");drain(*runtime);runtime->command("photo verify "+std::to_string(first));backend->arm();
    std::thread cancelled([&]{runtime->storage_once();});entered=backend->wait();
    if(!entered){backend->release();cancelled.join();check(false,"cancellation fixture entered worker");}
    tap(*runtime,34);backend->release();cancelled.join();runtime->update(101);
    check(!runtime->storage_pending()&&runtime->json().find("\"photo_cancel_requested\":true")!=std::string::npos,"AC cancels publication without queuing a second operation or interrupting an unsafe IO primitive");

    runtime->command("photo delete confirm "+std::to_string(first));backend->arm(true);
    std::thread committed([&]{runtime->storage_once();});entered=backend->wait();
    if(!entered){backend->release();committed.join();check(false,"delete commit fixture entered worker");}
    tap(*runtime,34);backend->release();committed.join();runtime->update(102);
    check(runtime->json().find("\"photo_count\":0")!=std::string::npos&&runtime->application().message().find("Photo deleted")==std::string::npos,"late-cancelled committed deletion never leaves a stale selected file or claims rollback");
    runtime->command("photo list");drain(*runtime);repository->list(catalog);
    check(catalog.count==0,"refresh after cancellation reports committed deletion truthfully");

    repository->store(phase27_test_jpeg(),first);runtime->command("photo list");drain(*runtime);
#if defined(__cpp_exceptions)
    backend->throw_memory=true;runtime->command("photo verify "+std::to_string(first));drain(*runtime);
    check(runtime->application().message().find("UNAVAILABLE")!=std::string::npos,"backend allocation exception is contained on storage worker");
    runtime->command("photo verify "+std::to_string(first));drain(*runtime);
    check(runtime->application().message()=="Stored JPEG checksum verified","calculator storage remains usable after allocation failure");
#endif
    runtime->command("photo verify "+std::to_string(first));backend->arm();
    std::thread restricted([&]{runtime->storage_once();});entered=backend->wait();
    if(!entered){backend->release();restricted.join();check(false,"restricted mode fixture entered worker");}
    runtime->command("exam");backend->release();restricted.join();runtime->update(103);
    const auto state=runtime->json();
    check(state.find("\"photos\":[]")!=std::string::npos&&state.find("\"photo_count\":0")!=std::string::npos&&runtime->command("photo list")==Status::Blocked,"restricted policy redacts catalog and rejects stale worker publication and new IO");
    check(runtime->command("camera capture")==Status::Blocked,"restricted runtime rejects capture before any unavailable sensor implementation");

    auto absent=std::make_unique<Runtime>(true);absent->start();
    check(absent->command("photos")==Status::Ok&&absent->command("photo list")==Status::Unavailable&&!absent->storage_pending(),"embedded-style missing photo backend remains explicitly unavailable");
    check(absent->command("camera capture")==Status::Unavailable&&absent->application().message().find("not qualified")!=std::string::npos,"capture cannot fabricate a photograph from a host fixture");
    absent->shutdown();check(absent->command("photo list")==Status::Blocked,"shutdown prevents new photo work");

    // A notification-driven worker must be reawakened when collection unblocks it.
    Session queued;SessionJournal queued_journal(queued);unsigned wakes=0;
    auto notified=std::make_unique<Runtime>(true,&queued_journal,false,nullptr,repository.get());
    notified->set_wakers(nullptr,nullptr,wake_count,&wakes);notified->start();notified->request_save();notified->storage_once();
    notified->command("photos");drain(*notified);
    check(wakes>=2,"session/photo completions wake the shared notification-driven storage service");
    {
        auto viewer=std::make_unique<Runtime>(true,nullptr,false,nullptr,repository.get());viewer->start();
        viewer->command("photo view "+std::to_string(first));drain(*viewer);
        check(viewer->json().find("\"photo_preview_visible\":true")!=std::string::npos,"direct-shutdown fixture first publishes a real decoded image");
        viewer->shutdown();
        check(viewer->json().find("\"photo_preview_visible\":false")!=std::string::npos,"direct Runtime shutdown releases published image even when Application power remains active");
    }
    {
        auto damaged=std::make_unique<Photos>();auto original=std::make_unique<PhotoRepository>(*damaged);uint32_t id=0;
        original->store(phase27_test_jpeg(),id);original->store(phase27_test_jpeg(),id);
        damaged->catalogs[0].resize(11);
        auto recovered=std::make_unique<PhotoRepository>(*damaged);
        auto gallery=std::make_unique<Runtime>(true,nullptr,false,nullptr,recovered.get());gallery->start();gallery->command("photos");drain(*gallery);
        check(gallery->application().message().find("READ ONLY")!=std::string::npos&&gallery->json().find("\"photo_count\":1")!=std::string::npos,"recovered catalog visibly explains read-only state while permitting verified older data");
        const auto before=damaged->mutations;
        tap(*gallery,5);tap(*gallery,27);drain(*gallery);
        check(damaged->mutations==before&&gallery->application().message().find("read-only")!=std::string::npos,"physical confirmed deletion cannot mutate degraded recovery data");
    }
}
