#include "pc/runtime.hpp"
#include "pc/matrix_scan.hpp"
#include "pc/transport.hpp"
#include "pc/work.hpp"
#include <chrono>
#include <condition_variable>
#include <mutex>
#include <thread>
extern void check(bool,const char *);
namespace {
using Clock=std::chrono::steady_clock;
struct Store final:pc::SessionStore {
    std::string slots[2];bool fail=false,torn=false,block=false,entered=false,released=false;
    std::mutex mutex;std::condition_variable changed;
    pc::Status read(unsigned slot,std::string &out) override {out=slots[slot];return out.empty()?pc::Status::Unavailable:pc::Status::Ok;}
    pc::Status write(unsigned slot,std::string_view bytes) override {
        if(block) {std::unique_lock<std::mutex> lock(mutex);entered=true;changed.notify_all();changed.wait(lock,[&]{return released;});}
        if(fail)return pc::Status::IoError;
        slots[slot]=bytes.substr(0,torn?bytes.size()/2:bytes.size());return pc::Status::Ok;
    }
    bool wait() {std::unique_lock<std::mutex> lock(mutex);return changed.wait_for(lock,std::chrono::seconds(3),[&]{return entered;});}
    void release() {std::lock_guard<std::mutex> lock(mutex);released=true;changed.notify_all();}
};
std::mutex pause_mutex;std::condition_variable pause_changed;bool paused=false,release_pause=false;
void pause_work() {
    std::unique_lock<std::mutex> lock(pause_mutex);
    if(!paused) {paused=true;pause_changed.notify_all();pause_changed.wait(lock,[]{return release_pause;});}
}
void arm_pause() {std::lock_guard<std::mutex> lock(pause_mutex);paused=false;release_pause=false;}
bool wait_pause() {std::unique_lock<std::mutex> lock(pause_mutex);return pause_changed.wait_for(lock,std::chrono::seconds(3),[]{return paused;});}
void resume_work() {std::lock_guard<std::mutex> lock(pause_mutex);release_pause=true;pause_changed.notify_all();}
bool deny(std::size_t) {return false;}
uint64_t field(std::string s,const char *name) {auto begin=s.find(std::string("\"")+name+"\":");return begin==std::string::npos?0:std::stoull(s.substr(begin+std::string(name).size()+3));}
bool same(const pc::Framebuffer &a,const pc::Framebuffer &b) {
    for(int y=0;y<a.height();++y)for(int x=0;x<a.width();++x)if(a.at(x,y)!=b.at(x,y))return false;return true;
}
struct Bus final:pc::MatrixBus {
    std::array<bool,49> pressed{};std::array<bool,7> released{{true,true,true,true,true,true,true}};
    int selected=-1;bool fail=false,invalid=false;
    pc::Status row(unsigned r,bool high) override {released[r]=high;if(!high)selected=int(r);return pc::Status::Ok;}
    pc::Status columns(unsigned &bits) override {
        if(fail)return pc::Status::IoError;
        bits=invalid?256:127;
        for(int c=0;!invalid&&c<7;++c)if(pressed[selected*7+c])bits&=~(1u<<c);
        return pc::Status::Ok;
    }
    void settle() override {}
};
struct Transport final:pc::PixelTransport {
    pc::Framebuffer image;unsigned calls=0;int fail_at=-1;bool asleep=false,aligned=true;
    Transport() {image.allocate(800,480);}
    pc::Status write(pc::Region region,const uint16_t *pixels,std::size_t count,unsigned timeout) override {
        aligned=aligned && reinterpret_cast<uintptr_t>(pixels)%64==0;
        if(int(calls++)==fail_at)return pc::Status::IoError;
        if(count!=std::size_t(region.width)*region.height||!region.valid(800,480)||!timeout)return pc::Status::Invalid;
        for(int y=0;y<region.height;++y)for(int x=0;x<region.width;++x)image.pixel(region.x+x,region.y+y,pixels[y*region.width+x]);
        return pc::Status::Ok;
    }
    pc::Status sleep(bool v) override {asleep=v;return pc::Status::Ok;}
    pc::Status brightness(unsigned) override {return pc::Status::Ok;}
};
}
void run_phase14_tests() {
    {
        pc::Runtime simulated(true), physical(false);
        pc::Status result=pc::Status::Invalid;
        check(!simulated.side_button_sample(false,0,result),"held side button at startup does not trigger");
        check(!simulated.side_button_sample(false,1000,result),"startup hold cannot open menu");
        check(!simulated.side_button_sample(true,1001,result) && !simulated.side_button_sample(true,1021,result),"side button release arms input");
        uint64_t now=1100;
        auto gesture=[&](pc::Runtime &rt,bool hold) {
            rt.side_button_sample(false,++now,result);
            rt.side_button_sample(false,now+=20,result);
            const bool long_event=hold&&rt.side_button_sample(false,now+=650,result);
            rt.side_button_sample(true,++now,result);
            const bool tap=rt.side_button_sample(true,now+=20,result);
            return hold?(long_event&&!tap):tap;
        };
        check(gesture(simulated,false)&&simulated.power_state()==pc::PowerState::DisplaySleep,"tap sleeps display");
        simulated.key({40,pc::KeyType::Press,now});
        check(simulated.power_state()==pc::PowerState::DisplaySleep,"keypad does not wake side-managed sleep");
        check(gesture(simulated,false)&&simulated.power_state()==pc::PowerState::Active,"tap wakes display");
        check(gesture(simulated,true)&&simulated.json().find("\"power_menu\":0")!=std::string::npos,"hold opens safe power menu");
        check(gesture(simulated,true)&&simulated.power_state()==pc::PowerState::Active,"confirming default cancels");
        gesture(simulated,true);gesture(simulated,false);gesture(simulated,false);
        check(gesture(simulated,true)&&simulated.power_state()==pc::PowerState::Idle,"side-only route enters idle");
        check(gesture(simulated,false)&&simulated.power_state()==pc::PowerState::Active,"tap wakes idle");
        gesture(simulated,true);gesture(simulated,false);gesture(simulated,false);gesture(simulated,false);
        check(gesture(simulated,true)&&simulated.power_state()==pc::PowerState::Shutdown,"side-only route enters soft shutdown");
        check(gesture(simulated,false)&&simulated.power_state()==pc::PowerState::Active,"side-only wake from soft shutdown");
        check(simulated.command("shutdown")==pc::Status::Ok,"diagnostic shutdown remains terminal");
        check(gesture(simulated,false)&&simulated.power_state()==pc::PowerState::Shutdown,"terminal diagnostic shutdown cannot be woken");
        physical.side_button_sample(true,++now,result);
        check(gesture(physical,false)&&result==pc::Status::Blocked&&physical.power_state()==pc::PowerState::Active,"unqualified hardware sleep remains blocked");
        physical.qualify_side_power();
        check(gesture(physical,false)&&physical.power_state()==pc::PowerState::DisplaySleep,"qualified backend accepts side gestures");
        check(gesture(physical,false)&&physical.power_state()==pc::PowerState::Active,"qualified backend can wake");

    }
    {
        pc::Runtime rt(true);
        pc::Framebuffer screen;
        screen.allocate(427,240);
        auto lit=[&] {
            unsigned count=0;
            for (int y=0;y<screen.height();++y) for (int x=0;x<screen.width();++x)
                if (screen.at(x,y)) ++count;
            return count;
        };
        auto draw=[&](uint64_t t){rt.update(t);rt.render(screen);return lit();};
        rt.begin_startup();
        check(draw(2000)==0 && rt.ui_motion_active(),"startup begins from an unlit frame");
        const auto forming=draw(2350);
        unsigned scattered=0;
        for (int y=0;y<screen.height();++y)
            for (int x=0;x<140;++x) if (screen.at(x,y)) ++scattered;
        check(forming>0 && scattered>0,"startup pixels move in from outside the logo");
        unsigned logo=draw(3240);
        check(logo>forming && logo>500 && logo<20000,"individual pixels assemble the full pop wordmark");
        unsigned revealed=draw(4040);
        check(revealed>logo && rt.ui_motion_active(),"startup crossfades into the launcher");
        check(draw(4320)>=revealed && !rt.ui_motion_active() &&
              rt.json().find("\"page\":\"apps\"")!=std::string::npos,"startup settles at Apps");
        pc::Status result=pc::Status::Invalid;
        auto tap=[&](uint64_t t) {
            rt.side_button_sample(false,t,result);rt.side_button_sample(false,t+20,result);
            rt.side_button_sample(true,t+70,result);rt.side_button_sample(true,t+90,result);
        };
        rt.side_button_sample(true,4350,result);
        tap(4400);
        check(rt.power_state()==pc::PowerState::DisplaySleep && draw(4500)>0 &&
              rt.display_fading(4500),"sleep fades instead of hard blanking");
        check(draw(4660)==0 && !rt.ui_motion_active(),"sleep settles at black");
        tap(4750);
        check(draw(4840)==0 && rt.display_fading(4840),"sleep wake fades from black without the logo");
        check(draw(5020)>logo && !rt.ui_motion_active(),"wake settles into the retained page");
        rt.set_ui_motion(false);rt.begin_startup();
        check(draw(5100)>logo && !rt.ui_motion_active(),"reduced motion skips the logo animation");
        tap(5180);
        check(draw(5270)==0 && !rt.ui_motion_active(),"reduced motion skips the sleep fade");
    }
    std::atomic<bool> deadline_cancel{false};std::atomic<unsigned> deadline_units{0};
    {pc::WorkScope scope(deadline_cancel,deadline_units,nullptr,0);auto integral=pc::numerical_integral("sin(100000*x)",0,1);
    check(pc::work_timed_out && !integral.ok,"cooperative deadline bounds numerical work");}
    pc::Runtime no_storage(true);
    check(no_storage.command("save session")==pc::Status::Unavailable,"unavailable storage request has explicit failure");
    check(no_storage.application().message().find("Save not queued")!=std::string::npos,"keypad storage failure is user-visible");
    Store store;pc::SessionJournal journal(store);pc::Runtime runtime(true,&journal);runtime.start();
    runtime.command("calc 1/3");runtime.command("store ans B");
    check(runtime.request_save()==pc::Status::Ok && store.slots[0].empty(),"async save enqueues without storage IO");
    for(int i=0;i<10;++i)runtime.request_save();
    check(field(runtime.json(),"save_coalesced")==10,"identical rapid saves coalesce");
    store.block=true;std::thread writer([&]{runtime.storage_once();});
    check(store.wait(),"storage worker enters controlled slow IO");
    auto begin=Clock::now();runtime.command("calc 2+2");runtime.request_save();runtime.command("calc 3+3");runtime.request_save();
    auto ms=std::chrono::duration<double,std::milli>(Clock::now()-begin).count();
    check(ms<200 && runtime.application().result()=="6","UI continues while storage is blocked");
    check(runtime.save()==pc::Status::Blocked,"synchronous helper cannot race active storage");
    store.release();writer.join();runtime.update(1);check(runtime.storage_once(),"latest pending save remains after active transaction");runtime.update(2);
    pc::SessionJournal reboot_journal(store);pc::Runtime reboot(true,&reboot_journal);
    check(reboot.start()==pc::Status::Ok && reboot.application().history_count()==3,"async journal restores newest coalesced snapshot");
    reboot.command("calc B");reboot.command("exact");check(reboot.application().result()=="1/3","async exact rational survives restore");
    store.fail=true;runtime.command("calc 7");runtime.request_save();runtime.storage_once();runtime.update(3);
    check(runtime.json().find("IO ERROR")!=std::string::npos,"storage exhaustion visible without blocking calculator");
    check(runtime.command("calc 8")==pc::Status::Ok,"calculator recovers from write error");store.fail=false;
    runtime.request_save();runtime.storage_once();runtime.update(4);
    store.torn=true;runtime.command("calc 9");runtime.request_save();runtime.storage_once();runtime.update(5);store.torn=false;
    pc::SessionJournal recover(store);std::string payload;
    check(recover.load(payload)==pc::Status::Ok,"interrupted write retains a valid generation");
    pc::Application valid(true);check(valid.restore_session(payload),"recovered generation semantically valid");
    check(recover.save("SESSION 99 invalid")==pc::Status::Ok,"fault injection commits envelope-valid unsupported schema");
    pc::SessionJournal semantic_journal(store);pc::Runtime semantic(true,&semantic_journal);
    check(semantic.start()==pc::Status::Ok,"semantic/schema corruption falls back to previous valid session");
    auto bad=valid.session();auto first=bad.find("0 \"\"");if(first!=std::string::npos)bad.replace(first,6,"nan \"\"");
    check(!valid.restore_session(bad),"invalid variable payload rejected transactionally");

    Store shutdown_store;pc::SessionJournal shutdown_journal(shutdown_store);pc::Runtime stopping(true,&shutdown_journal);stopping.start();
    stopping.command("calc 1");stopping.request_save();shutdown_store.block=true;std::thread shutdown_writer([&]{stopping.storage_once();});
    check(shutdown_store.wait(),"shutdown test holds a real active storage transaction");stopping.command("calc 2");
    begin=Clock::now();stopping.shutdown();
    check(std::chrono::duration<double,std::milli>(Clock::now()-begin).count()<200,"shutdown request does not wait on blocked storage");
    shutdown_store.release();shutdown_writer.join();stopping.update(1);stopping.storage_once();stopping.update(2);
    check(!stopping.storage_pending(),"shutdown drains latest pending data after active save");
    check(stopping.command("calc 3")==pc::Status::Blocked,"quiescent runtime refuses new state mutations");
    pc::Runtime math(true);math.set_worker_pause(pause_work);arm_pause();
    check(math.submit("integral 0 1 sin(100000*x)"),"long numerical job accepted");
    auto old_id=field(math.json(),"operation_id");std::thread compute([&]{math.work_once();});
    check(wait_pause(),"running quadrature reaches cooperative checkpoint");
    for(int i=0;i<8;++i)check(!math.submit("diff x^2"),"bounded compute queue rejects saturation");
    check(math.replace("diff x^3"),"newer request replaces active work without unsafe termination");
    resume_work();compute.join();math.json();check(math.work_once(),"replacement promoted after old worker finishes");
    auto result=math.json();check(result.find("(3)*x^2")!=std::string::npos && field(result,"operation_id")>old_id,"only newer operation result published with new ID");
    arm_pause();check(math.submit("integral 0 1 sin(100000*x)"),"next cancellation case queued");
    std::thread switching([&]{math.work_once();});check(wait_pause(),"app-switch test reaches running state");
    math.command("settings");resume_work();switching.join();check(math.json().find("cancelled")!=std::string::npos,"application change cooperatively cancels work");
    math.command("home");arm_pause();
    std::string many="x";for(int i=0;i<59;++i)many+="+x";
    check(math.submit("simplify "+many),"active symbolic cancellation accepted");
    std::thread symbolic_worker([&]{math.work_once();});check(wait_pause(),"symbolic postorder loop reaches cancellation checkpoint");
    math.cancel();resume_work();symbolic_worker.join();check(math.json().find("cancelled")!=std::string::npos,"running symbolic work cancels without publication");
    check(math.submit("diff x+"),"malformed job accepted for bounded evaluator error");math.work_once();
    check(math.json().find("failed")!=std::string::npos,"invalid async expression has explicit failed state");
    math.set_allocation_gate(deny);check(!math.submit("diff x^2"),"snapshot allocation budget denied safely");
    math.set_allocation_gate(nullptr);check(math.command("calc 2+2")==pc::Status::Ok,"UI usable after snapshot allocation denial");
    check(math.submit("simplify (x+1)^8"),"symbolic cancellation job accepted");math.cancel();
    check(!math.work_once() && math.json().find("cancelled")!=std::string::npos,"symbolic cancellation releases queued snapshot");
    math.shutdown();check(!math.submit("diff x") && !math.work_once(),"shutdown prohibits detached computation");

    pc::Runtime graph(true);pc::Framebuffer incremental,reference;incremental.allocate(800,480);reference.allocate(800,480);
    graph.command("graph x^2");graph.render(incremental);
    check(field(graph.json(),"graph_units")==0,"rendering graph does not sample on UI path");
    graph.set_worker_pause(pause_work);arm_pause();std::thread graph_worker([&]{graph.work_once();});
    check(wait_pause(),"graph sampler reaches cancellable checkpoint");
    for(int i=0;i<12;++i)graph.command("pan 0.25 0");
    auto desired=field(graph.json(),"graph_version");resume_work();graph_worker.join();graph.json();
    check(field(graph.json(),"graph_published")!=desired,"old viewport not published");
    check(graph.work_once(),"only newest viewport remains queued");auto ready=graph.json();
    check(field(ready,"graph_published")==desired && ready.find("graph_samples_ready\":true")!=std::string::npos,"new viewport publishes owned samples atomically");
    for(const auto *function:{"x^2","sin(x)","1/x","tan(x)","sin(x)/x"}) {
        graph.command(std::string("graph ")+function);graph.render(incremental);graph.work_once();graph.json();graph.render(incremental);
        pc::Application full=graph.application();full.background_graphs(false);full.command("pan 0 0");full.render(reference);
        check(same(incremental,reference),"background graph output matches independently resampled full reference");
        check(!graph.work_once(),"valid graph cache avoids repeated sample work");
    }
    auto version=field(graph.json(),"graph_version");graph.command("pan 1 0");graph.command("pan -1 0");
    check(!graph.work_once() && field(graph.json(),"graph_version")>version,"returning to cached viewport reuses valid samples");
    graph.set_allocation_gate(deny);graph.command("pan 2 0");check(graph.json().find("out of memory")!=std::string::npos,"graph allocation failure explicit and bounded");
    graph.set_allocation_gate(nullptr);graph.command("graph retry");check(graph.work_once(),"graph sampling recovers after memory pressure");graph.json();

    pc::Runtime preempted(true);preempted.set_worker_pause(pause_work);preempted.command("graph x^2");arm_pause();
    std::thread preempt_worker([&]{preempted.work_once();});check(wait_pause(),"graph preemption reaches running checkpoint");
    check(preempted.submit("diff x^2"),"mathematics preempts graph work");resume_work();preempt_worker.join();preempted.work_once();preempted.json();preempted.update(1);
    check(preempted.work_once(),"preempted graph reschedules after mathematics completion");
    check(preempted.json().find("graph_samples_ready\":true")!=std::string::npos,"preempted graph eventually publishes current viewport");
    Bus bus;std::array<bool,49> raw{};
    for(int key=0;key<49;++key) {
        bus.pressed.fill(false);bus.pressed[key]=true;
        check(pc::scan_matrix(bus,raw)==pc::Status::Ok && raw[key],"all 49 electrical matrix identities retained");
        unsigned count=0;for(bool bit:raw)count+=bit;check(count==1,"matrix scanner preserves exactly one closure");
    }
    bus.pressed[0]=bus.pressed[48]=true;check(pc::scan_matrix(bus,raw)==pc::Status::Ok && raw[0] && raw[48],"simultaneous closures retain diode-matrix semantics");
    bus.fail=true;check(pc::scan_matrix(bus,raw)==pc::Status::IoError,"electrical read failure reported");
    bool released=true;for(bool value:bus.released)released=released&&value;
    unsigned closures=0;for(bool value:raw)closures+=value;
    check(released && !closures,"fault releases every row and suppresses partial scan");
    bus.fail=false;bus.invalid=true;check(pc::scan_matrix(bus,raw)==pc::Status::Invalid,"out-of-range scan bits rejected");
    bus.invalid=false;check(pc::scan_matrix(bus,raw)==pc::Status::Ok,"scanner recovers after invalid bus state");
    pc::Keyboard keyboard;raw.fill(false);raw[0]=raw[1]=true;keyboard.update(raw,0);keyboard.update(raw,20);keyboard.reset(21);
    pc::KeyEvent event;unsigned releases=0;while(keyboard.pop(event))releases+=event.type==pc::KeyType::Release;
    check(releases==2 && !keyboard.down(0) && !keyboard.down(1),"scan recovery emits modifier releases");

    for(auto dimensions:{std::pair<int,int>{800,480},{1024,600},{1280,720}}) {
        pc::Framebuffer fast,slow;fast.allocate(dimensions.first,dimensions.second,1843200);slow.allocate(dimensions.first,dimensions.second,1843200);
        fast.logical_size(800,480);slow.logical_size(800,480);fast.clip(17,23,731,405);slow.clip(17,23,731,405);
        for(int index=0;index<12;++index) {
            int x=index*69-34,y=index*39-27,w=137,h=81;
            fast.rect(x,y,w,h,uint16_t(index+1));
            for(int row=std::max(0,y);row<std::min(480,y+h);++row)for(int col=std::max(0,x);col<std::min(800,x+w);++col)slow.pixel(col,row,uint16_t(index+1));
            check(same(fast,slow),"span fill equals independent scaled per-pixel clipping oracle");
        }
    }
    Transport transport;pc::TransportDisplay display(transport,{800,480,8});
    check(display.initialize()==pc::Status::Ok && display.staging_bytes()==12800,"bounded staging allocation initialized");
    pc::Framebuffer source;source.allocate(800,480);pc::display_pattern(source,pc::DisplayPattern::Bars);
    check(display.present(source,0,0,800,480)==pc::Status::Ok && same(source,transport.image),"mock transport receives exact full RGB565 frame");
    source.rect(3,7,17,9,0x1234);check(display.present(source,3,7,17,9)==pc::Status::Ok && same(source,transport.image),"partial compact tile preserves outside pixels");
    check(transport.aligned,"staging source is 64-byte aligned");
    check(display.present(source,799,0,2,1)==pc::Status::Invalid,"display region bounds checked");
    transport.fail_at=int(transport.calls);check(display.present(source,0,0,10,10)==pc::Status::IoError,"transport faults propagated");
    transport.fail_at=-1;check(display.present(source,0,0,10,10)==pc::Status::Ok,"transport recovers after failed transfer");
    check(display.brightness(101)==pc::Status::Invalid && display.sleep(true)==pc::Status::Ok && transport.asleep,"abstract backlight/sleep controls validated");
    for(auto pattern:{pc::DisplayPattern::Red,pc::DisplayPattern::Green,pc::DisplayPattern::Blue,pc::DisplayPattern::Checker,pc::DisplayPattern::Coordinates,pc::DisplayPattern::Text,pc::DisplayPattern::Math}) {
        pc::display_pattern(source,pattern);check(display.present(source,0,0,800,480)==pc::Status::Ok,"headless diagnostic pattern transferable");
    }
    pc::TransportDisplay oversized(transport,{1280,720,16});check(oversized.initialize(100)==pc::Status::Unavailable,"display memory budget fails without allocation");
    pc::HeadlessDisplay headless;pc::Runtime display_runtime(true);display_runtime.attach_display(&headless);
    display_runtime.render(source);display_runtime.command("calc 2");display_runtime.render(source);
    auto region=display_runtime.dirty_region();check(region.valid(800,480) && region.height<480,"runtime publishes bounded physical dirty rectangle");
    check(headless.frames()==2,"headless display integration accepts shared runtime frames");
    source.allocate(1024,600,1843200);check(display_runtime.render(source),"framebuffer resolution change forces valid redraw");
    check(display_runtime.dirty_region().valid(1024,600),"dirty region adapts to new physical dimensions");
    for(const auto *s:{"0.125","12.5e-1","9223372036854775807"})check(pc::rational_literal(s).valid,"stack-safe exact literal reuse");
    check(!pc::rational_literal("1.2.3").valid,"direct literal validation retains syntax protection");
    auto nested=std::string("x");for(int i=0;i<20;++i)nested="("+nested+"+1)";
    check(pc::symbolic("simplify",nested).ok,"deep symbolic regression after recursive stack reduction");
    std::string left="x";for(int i=0;i<59;++i)left+="+x";
    auto collected=pc::symbolic("simplify",left);
    check(collected.ok && collected.expression=="(60)*x","left-deep polynomial uses bounded postorder workspace");
}
