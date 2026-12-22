#include "pc/runtime.hpp"
#include "pc/work.hpp"
#include "pc/apps.hpp"
#include "pc/ui_draw.hpp"
#include "pc/startup_wordmark.inc"
#include <cmath>
#include <chrono>
#include <new>
namespace pc {
namespace {
using Clock=std::chrono::steady_clock;
double elapsed(Clock::time_point start) {return std::chrono::duration<double,std::milli>(Clock::now()-start).count();}
std::string visual(std::string s) {
    for(auto key:{"frame_ms","evaluation_ms","last_key","key_event"}) {
        auto begin=s.find(std::string(",\"")+key+"\":");
        if(begin!=std::string::npos) {auto end=s.find(',',begin+1);if(end!=std::string::npos)s.erase(begin,end-begin);}
    }
    return s;
}
}
namespace {
constexpr PowerState power_choices[]={PowerState::Active, PowerState::DisplaySleep, PowerState::Idle, PowerState::Shutdown};
}
unsigned Runtime::screen_level(uint64_t now) const {
    if (!display_fading(now)) return screen_fade_.to;
    const double t=now<screen_fade_.since?0.0:double(now-screen_fade_.since)/160;
    const double smooth=t*t*(3-2*t);
    return unsigned(std::lround(screen_fade_.from*(1-smooth)+screen_fade_.to*smooth));
}
void Runtime::begin_startup() {
    if (app_.restricted_) return;
    app_.command("apps");
    ++generation_;
    cancel();
    startup_pending_=ui_motion_.enabled;
    startup_running_=false;
}
Status Runtime::apply_side_power(PowerState next,uint64_t now) {
    const auto before=app_.power_.state();
    const auto level=screen_level(now);
    if (app_.restricted_ && (next==PowerState::Idle || next==PowerState::Shutdown))
        return Status::Blocked;
    const auto status=app_.power_.side_transition(next,side_power_qualified_);
    if (status!=Status::Ok) return status;
    side_managed_=next!=PowerState::Active;
#ifdef __EMSCRIPTEN__
    if (side_managed_ && app_.tutor_.pending) app_.tutor_key(":CLEAR");
#endif
    if (side_managed_) app_.shift_=app_.alpha_=app_.alpha_locked_=false;
    if (next==PowerState::DisplaySleep ||
        (next==PowerState::Active && (before==PowerState::DisplaySleep || before==PowerState::Idle)))
        screen_fade_={level,next==PowerState::Active?255u:0u,now};
    else
        screen_fade_={next==PowerState::Active?255u:0u,next==PowerState::Active?255u:0u,now};
    if (before==PowerState::Shutdown && next==PowerState::Active) begin_startup();
    if (next==PowerState::Idle || next==PowerState::Shutdown) {
        ++generation_;
        cancel();
    }
    if (next==PowerState::Shutdown && journal_ && !app_.restricted_ && app_.session()!=saved_)
        request_save();
    camera_policy();
    photo_policy();
    return status;
}
bool Runtime::side_button_sample(bool high,uint64_t now,Status &outcome) {
    if (!side_button_initialized_) {
        side_button_=SidePowerButton(high,now);
        side_button_initialized_=true;
        return false;
    }
    const auto gesture=side_button_.update(high,now);
    if (gesture==SideGesture::None) return false;
    outcome=Status::Blocked;
    if (shutting_down_ || !app_.power_.side_available(side_power_qualified_))
        return true;
    stop_startup();
    if (app_.power_.state()!=PowerState::Active) {
        outcome=apply_side_power(PowerState::Active,now);
    } else if (power_menu_>=0) {
        if (gesture==SideGesture::Tap) { power_menu_=(power_menu_+1)%4;outcome=Status::Ok; }
        else { const auto selected=power_choices[power_menu_];power_menu_=-1;outcome=apply_side_power(selected,now); }
    } else if (gesture==SideGesture::Hold) {
        if (!app_.restricted_) { power_menu_=0;outcome=Status::Ok; }
    } else {
        outcome=apply_side_power(PowerState::DisplaySleep,now);
    }
    return true;
}
Status Runtime::start() {
    if (exam_policy_) {
        const auto loaded = exam_policy_->boot(*mode_store_);
        app_.restricted_ = exam_policy_->restricted();
        if (app_.restricted_) {
            app_.command("exam");
            app_.exam_confirmed_ = exam_policy_->confirmed_restriction();
            app_.exam_requested_ = app_.exam_confirmed_;
            app_.message_ = loaded == Status::Ok ? "Exam lock restored"
                                                 : "Mode record unavailable / fail closed";
        }
    }
    camera_motion_.initialize(camera_now_);camera_policy();photo_policy();
    if(app_.restricted_) {storage_status_="BLOCKED";return Status::Blocked;}
    if(!journal_) {storage_status_="UNAVAILABLE";return Status::Unavailable;}
    std::string bytes;
    // Only semantically valid generations may win recovery. restore_session is transactional.
    auto status=journal_->load(bytes,[&](std::string_view candidate){return app_.restore_session(candidate);});
    storage_status_=status_name(status);has_saved_=status==Status::Ok;saved_=observed_=app_.session();return status;
}
bool Runtime::exam_indicator_ready() {
    if (!exam_policy_ || !exam_policy_->confirmed_restriction() ||
        !app_.restricted_ || !app_.exam_guard_ || !app_.exam_confirmed_ || shutting_down_)
        return false;
    if (exam_workers_drained_) return true;
    std::lock_guard<std::mutex> lock(mutex_);
    exam_workers_drained_ = !ready_ && !running_ && !finished_ && !graph_running_ &&
                            !storage_ready_ && !storage_running_ && !storage_finished_ &&
                            !photo_ready_ && !photo_running_ && !photo_finished_;
    return exam_workers_drained_;
}
Status Runtime::request_save() {
    if(shutting_down_)return Status::Blocked;
    auto reject=[&](Status status) {std::lock_guard<std::mutex> lock(mutex_);save_request_error_=status_name(status);storage_status_=save_request_error_;app_.message_="Save not queued: "+save_request_error_;return status;};
    if(app_.restricted_)return reject(Status::Blocked);
    if(!journal_)return reject(Status::Unavailable);
    auto bytes=app_.session();
    if(bytes.size()+128>SessionStore::max_bytes)return reject(Status::Invalid);
    std::lock_guard<std::mutex> lock(mutex_);
    if(!storage_available_) {save_request_error_=storage_status_="UNAVAILABLE";app_.message_="Save not queued: UNAVAILABLE";return Status::Unavailable;}
    save_request_error_.clear();
    if(has_saved_ && !storage_ready_ && !storage_running_ && !storage_finished_ && bytes==saved_) {++save_coalesced_;storage_status_="OK";return Status::Ok;}
    if(storage_ready_ && storage_pending_==bytes) {++save_coalesced_;return Status::Ok;}
    if(storage_running_ && storage_active_==bytes && !storage_ready_) {++save_coalesced_;return Status::Ok;}
    if(storage_ready_)++save_coalesced_;
    storage_pending_=std::move(bytes);storage_ready_=true;++save_id_;storage_status_="QUEUED";
    app_.message_="Save queued / committed status in diagnostics";
    if(storage_wake_)storage_wake_(storage_context_);
    return Status::Ok;
}
Status Runtime::save() {
    // Compatibility service for isolated native tests/boot tooling. User actions use request_save.
    if(app_.restricted_)return Status::Blocked;
    if(!journal_)return Status::Unavailable;
    collect();
    {std::lock_guard<std::mutex> lock(mutex_);if(storage_ready_||storage_running_||photo_ready_||photo_running_||photo_finished_)return Status::Blocked;storage_running_=true;}
    auto begin=Clock::now();auto bytes=app_.session();auto status=journal_->save(bytes);
    {std::lock_guard<std::mutex> lock(mutex_);storage_running_=false;storage_status_=status_name(status);storage_ms_=elapsed(begin);++save_writes_;}
    if(status==Status::Ok) {saved_=bytes;has_saved_=true;}
    return status;
}
bool Runtime::storage_once() {
    if(photo_once())return true;
    {
        std::lock_guard<std::mutex> lock(mutex_);
        if(!storage_ready_||storage_running_||storage_finished_||photo_running_||photo_finished_||!journal_)return false;
        storage_active_=std::move(storage_pending_);storage_pending_.clear();storage_ready_=false;
        storage_running_=true;photo_last_serviced_=false;active_save_id_=save_id_;storage_status_="WRITING";
    }
    auto begin=Clock::now();Status status=Status::IoError;
#if defined(__cpp_exceptions)
    try {status=journal_->save(storage_active_);}
    catch(const std::bad_alloc &) {status=Status::Unavailable;}
    catch(...) {status=Status::IoError;}
#else
    status=journal_->save(storage_active_);
#endif
    {
        std::lock_guard<std::mutex> lock(mutex_);
        storage_ms_=elapsed(begin);storage_result_=status;storage_completed_=std::move(storage_active_);
        storage_active_.clear();completed_save_id_=active_save_id_;storage_running_=false;storage_finished_=true;++save_writes_;
        storage_status_=!save_request_error_.empty()?save_request_error_:storage_ready_?"QUEUED":status_name(status);
    }
    return true;
}
bool Runtime::storage_pending() {
    std::lock_guard<std::mutex> lock(mutex_);return storage_ready_||storage_running_||storage_finished_||photo_ready_||photo_running_||photo_finished_;
}
bool Runtime::create_job(std::string_view cmd,uint64_t id) {
    if(allocation_gate_ && !allocation_gate_(sizeof(Application))) {job_status_="out of memory";return false;}
#if defined(__cpp_exceptions)
    try {
#endif
        std::unique_ptr<Application> next(new(std::nothrow) Application(app_));
        if(!next) {job_status_="out of memory";return false;}
        job_=std::move(next);job_command_=cmd;job_generation_=generation_;
        operation_id_=id?id:++next_operation_;work_units_=0;cancel_=false;ready_=true;job_status_="queued";
        if(compute_wake_)compute_wake_(compute_context_);
        return true;
#if defined(__cpp_exceptions)
    } catch(const std::bad_alloc &) {job_status_="out of memory";return false;}
#endif
}
bool Runtime::submit(std::string_view cmd) {
    if (cmd == "exam" || app_.exam_command_blocked(cmd)) return false;
    std::lock_guard<std::mutex> lock(mutex_);
    if(!worker_available_) {job_status_="worker unavailable";return false;}
    if(ready_||running_||finished_||shutting_down_||cmd.empty()||cmd.size()>512)return false;
    if(!create_job(cmd))return false;
    graph_resume_=graph_running_;graph_cancel_=true;return true;
}
bool Runtime::replace(std::string_view cmd) {
    if (cmd == "exam" || app_.exam_command_blocked(cmd)) return false;
    collect();std::lock_guard<std::mutex> lock(mutex_);
    if(!worker_available_||shutting_down_||cmd.empty()||cmd.size()>512)return false;
    ++generation_;cancel_=true;graph_resume_=graph_running_;graph_cancel_=true;
    if(running_) {replacement_=cmd;replacement_id_=++next_operation_;replacement_generation_=generation_;return true;}
    if(ready_) {ready_=false;job_.reset();}
    return create_job(cmd);
}
void Runtime::cancel() {
    if(camera_motion_.status().moving)camera_motion_.cancel(camera_motion_.status().operation);
    std::lock_guard<std::mutex> lock(mutex_);
    cancel_photos_locked();
    cancel_=true;graph_cancel_=true;graph_resume_=false;++generation_;replacement_.clear();
    if(ready_) {ready_=false;job_.reset();}
    if(graph_pending_)graph_pending_.reset();
    job_status_=running_?"cancelling":"cancelled";
    graph_status_=graph_running_?"cancelling":"cancelled";
}
bool Runtime::work_once() {
    std::unique_ptr<GraphJob> graph;
    bool math=false;
    {
        std::lock_guard<std::mutex> lock(mutex_);
        if(shutting_down_||running_||graph_running_)return false;
        if(ready_) {ready_=false;running_=true;job_status_="running";math=true;}
        else if(graph_pending_ && !graph_completed_) {graph=std::move(graph_pending_);graph_running_=true;graph_cancel_=false;graph_units_=0;graph_status_="running";}
        else return false;
    }
    auto begin=Clock::now();
    if(math) {
        Status status=Status::Invalid;bool timeout=false;
        {
            WorkScope scope(cancel_,work_units_,worker_pause_,2000);
#if defined(__cpp_exceptions)
            try {status=job_->command(job_command_);}catch(const std::bad_alloc &) {status=Status::Unavailable;}
#else
            status=job_->command(job_command_);
#endif
            timeout=work_timed_out;
        }
        std::lock_guard<std::mutex> lock(mutex_);
        worker_ms_=elapsed(begin);running_=false;finished_=true;
        job_status_=timeout?"timed out":cancel_?"cancelled":status==Status::Ok?"completed":"failed";
        if(timeout)cancel_=true;
    } else {
        bool timeout=false;
        {
            WorkScope scope(graph_cancel_,graph_units_,worker_pause_,1000);
            for(int i=0;i<4 && !work_cancelled();++i) {
                if(!graph->functions[i].empty() && graph->visible[i])sample_graph_into(graph->data[i],Calculator{},graph->functions[i],graph->environment,graph->viewport);
            }
            timeout=work_timed_out;
        }
        std::lock_guard<std::mutex> lock(mutex_);
        graph_ms_=elapsed(begin);graph_running_=false;
        if(!graph_cancel_ && !timeout && graph->version==graph_version_) {graph_completed_=std::move(graph);graph_status_="completed";}
        else {++graph_discarded_;graph_status_=timeout?"timed out":"cancelled";}
    }
    return true;
}
void Runtime::collect() {
    std::lock_guard<std::mutex> lock(mutex_);
    collect_photos_locked();
    if(storage_finished_) {
        if(storage_result_==Status::Ok) {saved_=std::move(storage_completed_);has_saved_=true;}
        storage_completed_.clear();storage_finished_=false;
        if(!app_.restricted_ && save_request_error_.empty())app_.message_=storage_result_==Status::Ok?"Session saved":"Storage "+std::string(status_name(storage_result_));
        if(storage_ready_) {if(save_request_error_.empty())storage_status_="QUEUED";}
        if((storage_ready_||photo_ready_)&&storage_wake_)storage_wake_(storage_context_);
    }
    if(finished_) {
        if(!cancel_ && generation_==job_generation_ && job_status_=="completed")app_.complete_job(*job_);
        else if(!cancel_ && generation_!=job_generation_)job_status_="discarded stale result";
        else if(!cancel_ && job_status_=="failed")app_.complete_job(*job_);
        app_.message_=job_status_;job_.reset();finished_=false;
        if(graph_resume_) {graph_desired_.clear();graph_resume_=false;}
        if(!replacement_.empty()) {
            auto replacement=std::move(replacement_);replacement_.clear();
            if(!shutting_down_ && generation_==replacement_generation_)create_job(replacement,replacement_id_);
        }
    }
    if(graph_completed_) {
        if(app_.page_==Page::Graph && graph_completed_->version==graph_version_ && graph_completed_->key==graph_desired_) {
            app_.graph_cache_=std::move(graph_completed_->data);app_.graph_dirty_=false;app_.graph_samples_ready_=true;
            graph_cached_=graph_completed_->key;graph_published_=graph_completed_->version;
        } else ++graph_discarded_;
        graph_completed_.reset();
    }
    if(!app_.graph_samples_ready_) {
        if(graph_pending_||graph_running_)app_.graph_note_="Sampling / input remains active";
        else if(graph_status_=="timed out")app_.graph_note_="Graph timed out / simplify function or retry";
        else if(graph_status_=="out of memory")app_.graph_note_="Graph memory limit / pan or retry";
        else if(graph_status_=="cancelled")app_.graph_note_="Graph cancelled / pan to resume";
        else if(graph_status_=="worker unavailable")app_.graph_note_="Graph worker unavailable";
    }
}
std::string Runtime::graph_key() const {
    std::string key;
    for(int i=0;i<4;++i)key+=std::to_string(app_.functions_[i].size())+":"+app_.functions_[i]+(app_.visible_[i]?"1":"0");
    for(double value:{app_.viewport_.xmin,app_.viewport_.xmax,app_.viewport_.ymin,app_.viewport_.ymax,app_.env_.ans})key+="/"+format_number(value,17);
    for(double value:app_.env_.variables)key+="/"+format_number(value,17);
    key+=app_.env_.gradian?"G":app_.env_.degrees?"D":"R";return key;
}
void Runtime::schedule_graph() {
    if(app_.page_!=Page::Graph || app_.power_.state()==PowerState::Idle || app_.power_.state()==PowerState::Shutdown) {
        std::lock_guard<std::mutex> lock(mutex_);
        if(!graph_desired_.empty()) {graph_cancel_=true;graph_pending_.reset();graph_desired_.clear();++graph_version_;}
        return;
    }
    auto key=graph_key();std::lock_guard<std::mutex> lock(mutex_);
    if(shutting_down_||key==graph_desired_)return;
    graph_desired_=key;++graph_version_;graph_cancel_=true;graph_pending_.reset();
    if(key==graph_cached_) {app_.graph_samples_ready_=true;graph_published_=graph_version_;graph_status_="cached";return;}
    app_.graph_samples_ready_=false;
    if(!worker_available_) {graph_status_="worker unavailable";return;}
    if(allocation_gate_ && !allocation_gate_(sizeof(GraphJob))) {graph_status_="out of memory";return;}
    std::unique_ptr<GraphJob> next(new(std::nothrow) GraphJob);
    if(!next) {graph_status_="out of memory";return;}
    next->functions=app_.functions_;next->visible=app_.visible_;next->environment=app_.env_;next->viewport=app_.viewport_;
    next->version=graph_version_;next->key=key;graph_pending_=std::move(next);graph_status_="queued";
    if(compute_wake_)compute_wake_(compute_context_);
}
void Runtime::requests() {
    auto cmd=app_.take_job();if(cmd.empty())return;
    if (cmd == "exam") { command(cmd); return; }
    if (app_.exam_command_blocked(cmd)) {
        app_.message_ = "Unavailable in exam lock";
        return;
    }
    if(cmd.substr(0,6)=="photo ")request_photo(cmd);
    else if(cmd.substr(0,7)=="camera ")command(cmd);
    else if(cmd=="save session")request_save();
    else if(!submit(cmd))app_.message_="Worker unavailable or busy / AC cancels";
}
void Runtime::key(const KeyEvent &event) {
    if (shutting_down_ || side_managed_) return;
    if (event.type==KeyType::Press) stop_startup();
    if (power_menu_>=0) {
        if (event.type==KeyType::Press && event.key>=0 && event.key<49) {
            const auto action=app_.keymap_[event.key].action;
            if (action==":UP") power_menu_=(power_menu_+3)%4;
            if (action==":DOWN") power_menu_=(power_menu_+1)%4;
            if (action==":BACK" || action==":EXIT") power_menu_=-1;
            if (action==":OK" || action==":EQUALS") {
                const auto selected=power_choices[power_menu_];power_menu_=-1;
                apply_side_power(selected,camera_now_);
            }
        }
        return;
    }
    collect();auto begin=Clock::now();auto page=app_.page_;
    const auto previous_photo_selected=app_.photo_selected_;
    const auto previous_photo_viewing=app_.photo_viewing_;
    if(event.type!=KeyType::Release)++generation_;
    bool photo_cancel_key=event.type==KeyType::Press&&event.key==33&&app_.photo_busy_;
    if(event.type==KeyType::Press && event.key==33)cancel();
    if(!photo_cancel_key)app_.key(event);
    else {app_.last_key_=event.key;app_.last_type_=event.type;app_.shift_=app_.alpha_=false;}
    camera_policy();photo_policy();
    if(page==Page::Photos&&app_.page_==Page::Photos&&
       (previous_photo_selected!=app_.photo_selected_||(previous_photo_viewing&&!app_.photo_viewing_))) {
        std::lock_guard<std::mutex> lock(mutex_);
        if(photo_job_&&photo_job_->operation==PhotoJob::Operation::View)cancel_photos_locked();
    }
    if(page!=app_.page_) {app_.alpha_locked_=false;cancel();}
    if(app_.page_!=Page::Photos)app_.clear_photo_preview();
    if(page!=app_.page_&&app_.page_==Page::Photos)request_photo("photo list");
    requests();schedule_graph();key_ms_=elapsed(begin);
}
Status Runtime::command(std::string_view cmd) {
    if((shutting_down_ || side_managed_) && cmd!="status")return Status::Blocked;
    if (app_.exam_command_blocked(cmd)) {
        app_.message_ = "Unavailable in exam lock";
        return Status::Blocked;
    }
    collect();
    if(cmd.substr(0,6)=="photo ") {
        if(app_.page_!=Page::Photos) {cancel();app_.page_=Page::Photos;}
        return request_photo(cmd);
    }
    if(cmd.substr(0,7)=="camera ") {
        camera_policy();
        Status status=Status::Invalid;
        if(cmd=="camera status")status=Status::Ok;
        else if(app_.restricted_||app_.power_.state()!=PowerState::Active)status=Status::Blocked;
        else if(cmd=="camera extend")status=camera_motion_.request(CameraDrive::Extend,camera_now_);
        else if(cmd=="camera retract")status=camera_motion_.request(CameraDrive::Retract,camera_now_);
        else if(cmd=="camera cancel"||cmd=="camera stop")status=camera_motion_.cancel(camera_motion_.status().operation);
        else if(cmd=="camera capture") {app_.camera_status_="Capture unavailable / sensor driver not qualified";app_.message_=app_.camera_status_;return Status::Unavailable;}
        else if(cmd=="camera acknowledge")status=camera_motion_.acknowledge(camera_now_);
        auto camera=camera_motion_.status();
        app_.message_="Camera "+std::string(camera_motion_state_name(camera.state))+" / "+camera_motion_fault_name(camera.fault);
        app_.camera_status_=app_.message_;
        return status;
    }
    if(cmd=="cancel") {cancel();return Status::Ok;}
    if(cmd=="save session"||cmd=="save settings"||cmd=="save graph")return request_save();
    if(cmd.substr(0,6)=="async ")return submit(cmd.substr(6))?Status::Ok:Status::Blocked;
    if(cmd.substr(0,8)=="replace ")return replace(cmd.substr(8))?Status::Ok:Status::Blocked;
    if(cmd=="graph retry") {std::lock_guard<std::mutex> lock(mutex_);graph_desired_.clear();}
    else {
        if(cmd!="status")++generation_;
        auto page=app_.page_;
        if (cmd == "exam") {
            exam_workers_drained_ = false;
            cancel();
            camera_motion_.inhibit(true);
            std::lock_guard<std::mutex> lock(mutex_);
            storage_pending_.clear();
            storage_ready_ = false;
            saved_.clear();
            observed_.clear();
        }
        auto status=app_.command(cmd);
        if (cmd == "exam" && status == Status::Ok && exam_policy_) {
            status = exam_policy_->enter(*mode_store_);
            app_.exam_confirmed_ = exam_policy_->confirmed_restriction();
            app_.message_ = app_.exam_confirmed_ ? "Exam lock saved / verification indicator available after checks"
                                                : "Lock active / mode record failed / indicator off";
        }
        camera_policy();photo_policy();
        if(page!=app_.page_) {app_.alpha_locked_=false;cancel();}
        if(app_.page_!=Page::Photos)app_.clear_photo_preview();
        if(page!=app_.page_&&app_.page_==Page::Photos)request_photo("photo list");
        requests();schedule_graph();return status;
    }
    schedule_graph();return Status::Ok;
}
void Runtime::camera_policy() {
    if(app_.power_.state()==PowerState::Shutdown && !side_managed_) {
        if(!shutting_down_)shutdown();
        else camera_motion_.shutdown();
    } else camera_motion_.inhibit(app_.restricted_ || app_.power_.state()!=PowerState::Active);
    const auto &camera=camera_motion_.status();
    app_.camera_status_=std::string(camera_motion_state_name(camera.state))+" / "+camera_motion_fault_name(camera.fault);
}
void Runtime::update(uint64_t now) {
    ui_clock_ready_=true;
    camera_now_=now;camera_policy();photo_policy();camera_motion_.update(now);camera_policy();
    collect();schedule_graph();
    if(!shutting_down_)app_.advance_time(now);
    if(!journal_||app_.restricted_||shutting_down_||app_.power_.state()==PowerState::Shutdown)return;
    auto bytes=app_.session();
    if(bytes!=observed_) {observed_=std::move(bytes);changed_ms_=now;}
    if(observed_!=saved_ && now>=changed_ms_+1500 && now>=last_attempt_ms_+30000) {last_attempt_ms_=now;request_save();}
}
void Runtime::shutdown() {
    camera_motion_.shutdown();
    collect();cancel();
    app_.clear_photo_preview();
    if(!app_.restricted_ && app_.session()!=saved_)request_save();
    std::lock_guard<std::mutex> lock(mutex_);shutting_down_=true;graph_cancel_=true;graph_pending_.reset();
}
void Runtime::input_fault(Status status) {
    app_.shift_=app_.alpha_=false;app_.message_="Input "+std::string(status_name(status));cancel();
}
void Runtime::track_ui_motion() {
    auto &m=ui_motion_;
    const auto page=app_.page_;
    const int grid=app_.app_page_;
    const int slot=std::clamp(app_.app_selected_,0,std::max(0,app_page_size(grid)-1));
    const int tx=22+204*(slot%4), ty=92+112*(slot/4);
    const bool eligible=ui_clock_ready_ && m.enabled && app_.power_.state()==PowerState::Active &&
        !app_.restricted_ && !app_.exam_guard_ && !app_.modal_open_ && power_menu_<0 && !startup_running_ && !display_fading(camera_now_) &&
        page!=Page::ExamMode && page!=Page::Diagnostics && page!=Page::Keyboard;
    // Timestamp from the main loop; drawing has no sleeps and never gates input.
    const auto now=camera_now_;
    const uint64_t cadence=display_ ? 32 : 16;
    const auto rest=[&](uint64_t start,unsigned duration){
        if(!duration||now<start||now-start>=duration) return 0.0;
        const double t=1.0-double((now-start)/cadence*cadence)/duration;
        return t*t*t; // ease out, with zero velocity at the destination
    };
    if(!m.primed||!eligible||!m.eligible) {
        m.duration=m.focus_duration=0;
        m.focus_x=tx;m.focus_y=ty;
    } else if(page!=m.page) {
        m.duration=m.focus_duration=0;
        m.focus_x=tx;m.focus_y=ty;
        if(page==Page::Apps||m.page==Page::Apps) {
            m.started=now;m.duration=176;m.slide_x=0;m.slide_y=page==Page::Apps?-14:20;
        }
    } else if(page==Page::Apps && grid!=m.grid) {
        m.started=now;m.duration=160;m.slide_x=grid>m.grid?28:-28;m.slide_y=0;
        m.focus_x=tx;m.focus_y=ty;m.focus_duration=0;
    } else if(page==Page::Apps && slot!=m.slot) {
        m.from_x=m.focus_x;m.from_y=m.focus_y;m.focus_started=now;m.focus_duration=145;
    }
    const auto a=rest(m.started,m.duration);
    m.shown_x=int(std::lround(m.slide_x*a));m.shown_y=int(std::lround(m.slide_y*a));
    if(a==0.0)m.duration=0;
    const auto b=rest(m.focus_started,m.focus_duration);
    m.focus_x=tx+int(std::lround((m.from_x-tx)*b));
    m.focus_y=ty+int(std::lround((m.from_y-ty)*b));
    if(b==0.0)m.focus_duration=0;
    app_.launcher_focus_x_=m.focus_x;app_.launcher_focus_y_=m.focus_y;
    m.page=page;m.grid=grid;m.slot=slot;m.primed=true;m.eligible=eligible;
}
void Runtime::draw_power_menu(Framebuffer &frame) {
    ui::ThemeScope theme(app_.dark_theme_);
    frame.rect(0,0,854,480,ui::paper());
    ui::label(frame,200,65,"Power",ui::ink(),ui::DisplayFace);
    constexpr const char *names[]={"Cancel","Display sleep","Idle","Shut down"};
    for (int i=0;i<4;++i)
        ui::option_row(frame,195,131+i*59,464,48,i+1,names[i],"",power_menu_==i);
    ui::label(frame,200,403,"Side button: tap to move, hold to select",ui::muted(),ui::Caption);
}
namespace {
constexpr unsigned startup_duration_ms=3000;
constexpr unsigned startup_reveal_ms=2260;
constexpr unsigned startup_tiles_ms=1552;
constexpr int startup_width=266;
constexpr int startup_units_per_tile=2;
unsigned logo_cell(int x,int y) {
    const int i=y*startup_art::width+x;
    const unsigned packed=startup_art::mask[i/2];
    return (i&1)?packed&15:packed>>4;
}
void draw_startup_tiles(Framebuffer &frame,unsigned elapsed,int left,int top,int h) {
    using namespace startup_art;
    struct V { float x,y,z; };
    struct Tile { int x0,y0,w,h; float age,pcx,pcy,depth,spin,tilt,roll; unsigned seed; };
    Tile tiles[80]{}; unsigned count=0;
    const auto sat=[](float x){return std::clamp(x,0.f,1.f);};
    const auto shade=[](float r,float g,float b,float l){
        return ui::rgb565(unsigned(std::clamp(r*l,0.f,255.f)),unsigned(std::clamp(g*l,0.f,255.f)),unsigned(std::clamp(b*l,0.f,255.f)));
    };
    constexpr int dx[]={-185,-45,180,82},dy[]={-92,142,63,-161};
    for (int glyph=0;glyph<4;++glyph) for (int y=0;y<height;y+=startup_units_per_tile)
        for (int col=0;col<(glyph==3?1:3);++col) {
            const int x=glyph*7+col*startup_units_per_tile;
            if (!logo_cell(x,y)) continue;
            unsigned seed=unsigned(x+1+y*width)*0x9e3779b1u; seed^=seed>>13;
            const unsigned delay=48+glyph*96+y*9+col*21+(seed&63u)+(glyph==3?80:0);
            if(elapsed<=delay) continue;
            const float t=sat(float(elapsed-delay)/(462.f+float((seed>>7)&63u)));
            const float rem=1-t, curve=rem*rem*rem, arc=4*t*rem*rem;
            const int x0=(x*startup_width+width-1)/width,x1=((x+2)*startup_width+width-1)/width;
            const int y0=(y*h+height-1)/height,y1=((y+2)*h+height-1)/height;
            const float from_x=dx[glyph]+int((seed>>15)%177u)-88, from_y=dy[glyph]+int((seed>>23)%119u)-59;
            const float cx=left+.5f*(x0+x1),cy=top+.5f*(y0+y1);
            const float back=-(180+int((seed>>9)%210u))*(rem*rem);
            const float ang=rem*(2.00f+.7f*float((seed>>4)&7u)/7.f);
            tiles[count++]={left+x0,top+y0,x1-x0,y1-y0,t,
                           cx+from_x*curve+((seed&128u)?51:-51)*arc,cy+from_y*curve-47*arc,back,
                           ang*((seed&1u)?-1:1),rem*((seed&2u)?-.94f:.94f),
                           rem*((seed&4u)?-.70f:.70f),seed};
        }
    // One low-light bloom and shock ring behind the glyph, not a full-frame filter.
    const float pulse=sat(1-std::abs(float(elapsed)-940)/430.f);
    if(pulse>0){
        const int cy=240, cx=427;
        for(int s=24;s>=1;--s){
            const float fall=(25.f-s)/25.f;
            const int w=7*s,hg=3*s;
            const auto c=shade(12,22,43,pulse*fall*fall);
            // Paint only the bands that stay visible; nested rectangles would
            // overdraw more than a full screen's worth of pixels at the peak.
            frame.rect(cx-w,cy-hg,2*w,3,c);
            frame.rect(cx-w,cy+hg-3,2*w,3,c);
            if(hg>3){
                frame.rect(cx-w,cy-hg+3,7,2*hg-6,c);
                frame.rect(cx+w-7,cy-hg+3,7,2*hg-6,c);
            }
        }
    }
    const float ring=(float(elapsed)-900)/355;
    if(ring>0 && ring<1){
        const float rad=84+190*ring, lum=(1-ring)*(1-ring);
        for(int i=0;i<110;++i){
            if(i%9==0) continue;
            const float angle=float(i)*.057119866f;
            const int x=427+int(std::cos(angle)*rad), y=240+int(std::sin(angle)*rad*.36f);
            frame.rect(x,y,3,1,shade(90,153,227,.42f*lum));
        }
    }
    // Draw trajectory accents first so they never obscure the tile faces.
    for(unsigned j=0;j<count;++j){
        const auto &q=tiles[j];const float t=q.age;
        if(t>=.75f || !(q.seed&32u))continue;
        const float a=sat(9*t)*sat((.75f-t)*2.5f),cx=left+startup_width*.5f,cy=top+h*.5f;
        const float dx2=(q.pcx-cx)*.12f,dy2=(q.pcy-cy)*.12f;
        for(int k=1;k<=4;++k){
            const float r=k*.28f;
            frame.rect(int(q.pcx+dx2*r),int(q.pcy+dy2*r),k==1?2:1,k==1?2:1,shade(93,172,255,a*(.68f-r*.42f)));
        }
    }
    std::sort(tiles,tiles+count,[](const Tile &a,const Tile &b){return a.depth<b.depth;});
    constexpr unsigned sides[][4]={{0,1,2,3},{5,4,7,6},{4,0,3,7},{1,5,6,2},{4,5,1,0},{3,2,6,7}};
    auto quad=[&](const V p[4],uint16_t color) {
        if (!color) return;
        const float lo=std::min({p[0].y,p[1].y,p[2].y,p[3].y}),hi=std::max({p[0].y,p[1].y,p[2].y,p[3].y});
        const int y0=std::max(0,int(std::ceil(lo-.5f))), y1=std::min(480,int(std::ceil(hi-.5f)));
        for(int y=y0;y<y1;++y){
            float l=854,r=0; const float sy=y+.5f;
            for(unsigned i=0;i<4;++i){
                const V a=p[i],b=p[(i+1)&3u];
                if((a.y<=sy&&sy<b.y)||(b.y<=sy&&sy<a.y)){
                    const float x=a.x+(b.x-a.x)*(sy-a.y)/(b.y-a.y);
                    l=std::min(l,x);r=std::max(r,x);
                }
            }
            const int x0=int(std::ceil(l-.5f)),x1=int(std::ceil(r-.5f));
            if(x1>x0)frame.rect(x0,y,x1-x0,1,color);
        }
    };
    for(unsigned j=0;j<count;++j){
        const auto &q=tiles[j];const float t=q.age;
        if(t>=.999f){frame.rect(q.x0,q.y0,q.w,q.h,ui::rgb565(238,245,255));continue;}
        const float rem=1-t, alpha=sat(t*6),sm=t*t*(3-2*t);
        const float bounce=.125f*std::max(0.f,1-std::abs(t-.78f)*4.6f);
        const float size=.36f+.64f*sm+bounce;
        const float cx=std::cos(q.tilt),sx=std::sin(q.tilt),cy=std::cos(q.spin),sy=std::sin(q.spin),cz=std::cos(q.roll),sz=std::sin(q.roll);
        V p[8]{}; const float thick=7.f*sat(rem*3.f);
        for(unsigned i=0;i<8;++i){
            const unsigned k=i&3u;
            const float x=(k==1||k==2?1:-1)*q.w*.5f*size,y=(k>=2?1:-1)*q.h*.5f*size,z=i<4?0:-thick;
            const float ay=y*cx-z*sx,az=y*sx+z*cx;
            const float ax=x*cy+az*sy,rz=-x*sy+az*cy;
            const float pers=440.f/(440.f-q.depth-rz);
            p[i]={q.pcx+(ax*cz-ay*sz)*pers,q.pcy+(ax*sz+ay*cz)*pers,rz};
        }
        unsigned order[]={0,1,2,3,4,5};float rank[6]{};
        for(unsigned i=0;i<6;++i)for(unsigned k:sides[i])rank[i]+=p[k].z;
        std::sort(order,order+6,[&](unsigned a,unsigned b){return rank[a]<rank[b];});
        for(unsigned f:order){
            V v[4];for(unsigned i=0;i<4;++i)v[i]=p[sides[f][i]];
            const float winding=(v[1].x-v[0].x)*(v[2].y-v[0].y)-(v[1].y-v[0].y)*(v[2].x-v[0].x);
            if(winding<=0.f)continue;
            const float l=f==0?.84f+.16f*sm : f==1?.82f : f==4?.69f : .47f;
            const bool violet=(q.seed&16u)!=0;
            quad(v,shade((violet?107:52)+(violet?131:186)*sm,(violet?116:177)+(violet?129:68)*sm,252+3*sm,l*alpha));
        }
    }
}
}
void Runtime::draw_startup(Framebuffer &frame,unsigned elapsed) {
    using namespace startup_art;
    const int w=startup_width,h=w*height/width,left=(854-w)/2;
    const double f=std::clamp((double(elapsed)-startup_reveal_ms)/
                              (startup_duration_ms-startup_reveal_ms),0.0,1.0);
    const double reveal=f*f*(3-2*f);
    const int top=(480-h)/2-int(std::lround(9*reveal));
    if (elapsed<startup_tiles_ms) {
        draw_startup_tiles(frame,elapsed*1264u/startup_tiles_ms,left,top,h);
        return;
    }
    if (reveal>0) frame.scale_to_black(unsigned(std::lround(255*reveal)));
    const auto logo_opacity=unsigned(std::lround(255*(1-reveal)));
    frame.blend_mask4(mask,width,height,left,top,w,h,ui::rgb565(238,245,255),logo_opacity);
    if (elapsed<2070) {
        uint8_t shine[sizeof(mask)]{};
        const double center=-8.0+43.0*(elapsed-startup_tiles_ms)/(2070-startup_tiles_ms);
        for (int i=0;i<width*height;++i) {
            const unsigned ink=(i&1)?mask[i/2]&15:mask[i/2]>>4;
            if (!ink) continue;
            const double distance=std::abs(i%width+.42*(i/width)-center);
            const double sheen=std::max(0.0,1.0-distance/5.5);
            const unsigned a=unsigned(std::lround(ink*sheen*sheen));
            shine[i/2]|=uint8_t(a<<((i&1)?0:4));
        }
        frame.blend_mask4(shine,width,height,left,top,w,h,ui::rgb565(113,200,255),logo_opacity*5/6);
    }
}
bool Runtime::render(Framebuffer &frame,bool force) {
    if (startup_pending_) { startup_pending_=false;startup_running_=true;startup_since_=camera_now_; }
    const auto startup_ms=camera_now_>=startup_since_?camera_now_-startup_since_:0;
    if (startup_ms>=startup_duration_ms) startup_running_=false;
    const int startup_frame=startup_running_?int(startup_ms/16*16):-1;
    const unsigned luminance=screen_level(camera_now_);
    collect();schedule_graph();track_ui_motion();
    const auto &m=ui_motion_;
    auto motion_key=":"+std::to_string(m.shown_x)+":"+std::to_string(m.shown_y)+":"+std::to_string(power_menu_)+":"+std::to_string(startup_frame)+":"+std::to_string(luminance);
    if(app_.page_==Page::Apps)
        motion_key+=":"+std::to_string(m.focus_x)+":"+std::to_string(m.focus_y);
    auto state=visual(app_.json())+std::to_string(int(app_.power_.state()))+motion_key;
    std::string diagnostics;
    {std::lock_guard<std::mutex> lock(mutex_);diagnostics="JOB "+job_status_+" / STORE "+storage_status_;}
    if(app_.page_==Page::Diagnostics)state+=diagnostics;
    if(app_.page_==Page::Keyboard)state+=std::to_string(app_.last_key_)+std::to_string(int(app_.last_type_));
    std::string header=std::to_string(int(app_.page_))+std::to_string(app_.env_.degrees)+std::to_string(app_.env_.gradian)+std::to_string(app_.shift_)+std::to_string(app_.alpha_)+std::to_string(app_.alpha_locked_)+std::to_string(app_.restricted_)+std::to_string(app_.exam_confirmed_)+std::to_string(int(app_.power_.state()))+":"+std::to_string(app_.sim_battery_mv_)+":"+std::to_string(app_.sim_charging_)+":"+std::to_string(app_.exact_mode_)+":"+std::to_string(int(app_.number_format_))+":"+std::to_string(app_.precision_)+":"+std::to_string(app_.complex_mode_)+":"+std::to_string(app_.format_view_)+":"+std::to_string(app_.show_option_numbers_)+":"+std::to_string(app_.home_history_browse_)+":"+std::to_string(app_.home_history_selected_)+":"+std::to_string(app_.dark_theme_)+":"+std::to_string(power_menu_)+":"+std::to_string(startup_frame)+":"+std::to_string(luminance);
    bool same_buffer=frame.data()==previous_buffer_ && frame.width()==previous_width_ && frame.height()==previous_height_;
    if(!force && same_buffer && state==previous_visual_) {
        app_.frame_ms_=0;++skipped_;
        if(display_ && display_retry_ && display_retry_attempts_<3 && frame.ready()) {
            display_status_=display_->present(frame,dirty_.x,dirty_.y,dirty_.width,dirty_.height);
            display_retry_=display_status_!=Status::Ok;if(display_retry_) {++display_errors_;++display_retry_attempts_;}
        }
        return false;
    }
    // During the entrance, present the whole interior, including the final unshifted frame.
    bool partial=!force && same_buffer && header==previous_header_ && app_.page_==Page::Home &&
        power_menu_<0 && startup_frame<0 && luminance==255 && m.duration==0 && previous_header_.find(":entering")==std::string::npos;
    if(m.duration!=0)header+=":entering";
    frame.logical_size(854,480);
    if(partial) {frame.clip(0,80,854,374);++partial_;}else frame.reset_clip();
    if (startup_frame>=0 && unsigned(startup_frame)<=startup_reveal_ms) frame.clear(0);
    else if (power_menu_>=0) draw_power_menu(frame);
    else if (side_managed_ && luminance==0) frame.clear(0);
    else if (side_managed_) app_.render_overhauled(frame,true);
    else app_.render(frame);
    if(power_menu_<0 && !side_managed_ && (m.shown_x||m.shown_y))frame.slide_band(82,430,m.shown_x,m.shown_y,ui::paper_color(app_.dark_theme_));
    if(power_menu_<0 && !side_managed_ && app_.page_==Page::Diagnostics)frame.text(20,350,diagnostics,0x25b8,1,false);
    frame.reset_clip();
    if (startup_frame>=0) draw_startup(frame,unsigned(startup_frame));
    else if (luminance!=255) frame.scale_to_black(luminance);
    int top=partial?int(int64_t(80)*frame.height()/480):0;
    int bottom=partial?int((int64_t(454)*frame.height()+479)/480):frame.height();
    dirty_={0,top,frame.width(),bottom-top};updated_pixels_+=uint64_t(dirty_.width)*dirty_.height;
    if(display_) {
        display_retry_attempts_=0;
        display_status_=display_->present(frame,dirty_.x,dirty_.y,dirty_.width,dirty_.height);
        display_retry_=display_status_!=Status::Ok;if(display_retry_) {++display_errors_;++display_retry_attempts_;}
    }
    previous_visual_=visual(app_.json())+std::to_string(int(app_.power_.state()))+motion_key;
    if(app_.page_==Page::Diagnostics)previous_visual_+=diagnostics;
    previous_header_=header;previous_buffer_=frame.data();previous_width_=frame.width();previous_height_=frame.height();++rendered_;return true;
}
std::string Runtime::json() {
    collect();std::lock_guard<std::mutex> lock(mutex_);auto result=app_.json();result.pop_back();
    const char *power=app_.power_.state()==PowerState::Active?"active":app_.power_.state()==PowerState::DisplaySleep?"display_sleep":app_.power_.state()==PowerState::Idle?"idle":"shutdown";
    result+=",\"power_state\":\""+std::string(power)+"\",\"power_menu\":"+std::to_string(power_menu_)+",\"startup_animating\":"+(startup_pending_||startup_running_?"true":"false");
    const auto camera=camera_motion_.status();
    result+=",\"camera_motion\":\""+std::string(camera_motion_state_name(camera.state))+"\",\"camera_motion_fault\":\""+camera_motion_fault_name(camera.fault)+"\",\"camera_operation\":"+std::to_string(camera.operation)+",\"camera_moving\":"+(camera.moving?"true":"false")+",\"camera_inhibited\":"+(camera.inhibited?"true":"false")+",\"camera_stop_confirmed\":"+(camera.stop_confirmed?"true":"false")+",\"camera_position_mm\":"+format_number(camera_motion_.position_mm(), 3);
    result+=",\"photo_operation\":"+std::to_string(photo_ticket_)+",\"photo_completed\":"+std::to_string(photo_completed_)+",\"photo_queued\":"+(photo_ready_?"true":"false")+",\"photo_running\":"+(photo_running_?"true":"false")+",\"photo_cancel_requested\":"+(photo_cancel_?"true":"false")+",\"photo_ms\":"+format_number(photo_ms_,8);
    result+=",\"photo_job_bytes\":"+std::to_string(sizeof(PhotoJob))+",\"photo_repository_bytes\":"+std::to_string(sizeof(PhotoRepository));
    result+=",\"display_status\":\""+std::string(status_name(display_status_))+"\",\"display_errors\":"+std::to_string(display_errors_)+",\"updated_pixels\":"+std::to_string(updated_pixels_)+",\"dirty_region\":["+std::to_string(dirty_.x)+","+std::to_string(dirty_.y)+","+std::to_string(dirty_.width)+","+std::to_string(dirty_.height)+"]";
    return result+",\"job_status\":\""+job_status_+"\",\"storage_status\":\""+storage_status_+"\",\"graph_status\":\""+graph_status_+"\",\"operation_id\":"+std::to_string(operation_id_)+",\"work_units\":"+std::to_string(work_units_.load())+",\"graph_units\":"+std::to_string(graph_units_.load())+",\"graph_version\":"+std::to_string(graph_version_)+",\"graph_published\":"+std::to_string(graph_published_)+",\"graph_discarded\":"+std::to_string(graph_discarded_)+",\"save_id\":"+std::to_string(save_id_)+",\"save_completed\":"+std::to_string(completed_save_id_)+",\"save_coalesced\":"+std::to_string(save_coalesced_)+",\"save_writes\":"+std::to_string(save_writes_)+",\"async_storage\":true,\"worker_ms\":"+format_number(worker_ms_,8)+",\"graph_ms\":"+format_number(graph_ms_,8)+",\"storage_ms\":"+format_number(storage_ms_,8)+",\"key_ms\":"+format_number(key_ms_,8)+",\"rendered_frames\":"+std::to_string(rendered_)+",\"skipped_frames\":"+std::to_string(skipped_)+",\"partial_frames\":"+std::to_string(partial_)+"}";
}
}
