#include "pc/runtime.hpp"
#include "pc/work.hpp"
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
bool Runtime::side_button_sample(bool high,uint64_t now,Status &outcome) {
    if (!side_button_initialized_) {
        side_button_=SideButton(high,now);
        side_button_initialized_=true;
        return false;
    }
    if (!side_button_.update(high,now)) return false;
    const auto state=app_.power_.state();
    const auto next=state==PowerState::Active ? PowerState::DisplaySleep : PowerState::Active;
    outcome=app_.power_.transition(next);
    if (outcome==Status::Ok) { camera_policy(); photo_policy(); }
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
    if(app_.page_!=Page::Graph) {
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
    if(shutting_down_)return;
    collect();auto begin=Clock::now();auto page=app_.page_;
    const auto previous_photo_selected=app_.photo_selected_;
    const auto previous_photo_viewing=app_.photo_viewing_;
    if(event.type!=KeyType::Release)++generation_;
    bool photo_cancel_key=event.type==KeyType::Press&&event.key==6&&app_.photo_busy_;
    if(event.type==KeyType::Press && event.key==6)cancel();
    if(!photo_cancel_key)app_.key(event);
    else {app_.last_key_=event.key;app_.last_type_=event.type;app_.shift_=app_.alpha_=false;}
    camera_policy();photo_policy();
    if(page==Page::Photos&&app_.page_==Page::Photos&&
       (previous_photo_selected!=app_.photo_selected_||(previous_photo_viewing&&!app_.photo_viewing_))) {
        std::lock_guard<std::mutex> lock(mutex_);
        if(photo_job_&&photo_job_->operation==PhotoJob::Operation::View)cancel_photos_locked();
    }
    if(page!=app_.page_)cancel();
    if(app_.page_!=Page::Photos)app_.clear_photo_preview();
    if(page!=app_.page_&&app_.page_==Page::Photos)request_photo("photo list");
    requests();schedule_graph();key_ms_=elapsed(begin);
}
Status Runtime::command(std::string_view cmd) {
    if(shutting_down_ && cmd!="status")return Status::Blocked;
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
        if(page!=app_.page_)cancel();
        if(app_.page_!=Page::Photos)app_.clear_photo_preview();
        if(page!=app_.page_&&app_.page_==Page::Photos)request_photo("photo list");
        requests();schedule_graph();return status;
    }
    schedule_graph();return Status::Ok;
}
void Runtime::camera_policy() {
    if(app_.power_.state()==PowerState::Shutdown) {
        if(!shutting_down_)shutdown();
        else camera_motion_.shutdown();
    } else camera_motion_.inhibit(app_.restricted_ || app_.power_.state()!=PowerState::Active);
    const auto &camera=camera_motion_.status();
    app_.camera_status_=std::string(camera_motion_state_name(camera.state))+" / "+camera_motion_fault_name(camera.fault);
}
void Runtime::update(uint64_t now) {
    camera_now_=now;camera_policy();photo_policy();camera_motion_.update(now);camera_policy();
    collect();schedule_graph();
    if(!journal_||app_.restricted_||shutting_down_)return;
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
bool Runtime::render(Framebuffer &frame,bool force) {
    collect();schedule_graph();auto state=visual(app_.json())+std::to_string(int(app_.power_.state()));
    std::string diagnostics;
    {std::lock_guard<std::mutex> lock(mutex_);diagnostics="JOB "+job_status_+" / STORE "+storage_status_;}
    if(app_.page_==Page::Diagnostics)state+=diagnostics;
    if(app_.page_==Page::Keyboard)state+=std::to_string(app_.last_key_)+std::to_string(int(app_.last_type_));
    std::string header=std::to_string(int(app_.page_))+std::to_string(app_.env_.degrees)+std::to_string(app_.env_.gradian)+std::to_string(app_.shift_)+std::to_string(app_.alpha_)+std::to_string(app_.restricted_)+std::to_string(app_.exam_confirmed_)+std::to_string(int(app_.power_.state()));
    bool same_buffer=frame.data()==previous_buffer_ && frame.width()==previous_width_ && frame.height()==previous_height_;
    if(!force && same_buffer && state==previous_visual_) {
        app_.frame_ms_=0;++skipped_;
        if(display_ && display_retry_ && display_retry_attempts_<3 && frame.ready()) {
            display_status_=display_->present(frame,dirty_.x,dirty_.y,dirty_.width,dirty_.height);
            display_retry_=display_status_!=Status::Ok;if(display_retry_) {++display_errors_;++display_retry_attempts_;}
        }
        return false;
    }
    bool partial=!force && same_buffer && header==previous_header_ && app_.page_==Page::Home;
    frame.logical_size(854,480);
    if(partial) {frame.clip(0,80,854,374);++partial_;}else frame.reset_clip();
    app_.render(frame);
    if(app_.page_==Page::Diagnostics)frame.text(20,350,diagnostics,0x25b8,1,false);
    frame.reset_clip();
    int top=partial?int(int64_t(80)*frame.height()/480):0;
    int bottom=partial?int((int64_t(454)*frame.height()+479)/480):frame.height();
    dirty_={0,top,frame.width(),bottom-top};updated_pixels_+=uint64_t(dirty_.width)*dirty_.height;
    if(display_) {
        display_retry_attempts_=0;
        display_status_=display_->present(frame,dirty_.x,dirty_.y,dirty_.width,dirty_.height);
        display_retry_=display_status_!=Status::Ok;if(display_retry_) {++display_errors_;++display_retry_attempts_;}
    }
    previous_visual_=visual(app_.json())+std::to_string(int(app_.power_.state()));
    if(app_.page_==Page::Diagnostics)previous_visual_+=diagnostics;
    previous_header_=header;previous_buffer_=frame.data();previous_width_=frame.width();previous_height_=frame.height();++rendered_;return true;
}
std::string Runtime::json() {
    collect();std::lock_guard<std::mutex> lock(mutex_);auto result=app_.json();result.pop_back();
    const char *power=app_.power_.state()==PowerState::Active?"active":app_.power_.state()==PowerState::DisplaySleep?"display_sleep":app_.power_.state()==PowerState::Idle?"idle":"shutdown";
    result+=",\"power_state\":\""+std::string(power)+"\"";
    const auto camera=camera_motion_.status();
    result+=",\"camera_motion\":\""+std::string(camera_motion_state_name(camera.state))+"\",\"camera_motion_fault\":\""+camera_motion_fault_name(camera.fault)+"\",\"camera_operation\":"+std::to_string(camera.operation)+",\"camera_moving\":"+(camera.moving?"true":"false")+",\"camera_inhibited\":"+(camera.inhibited?"true":"false")+",\"camera_stop_confirmed\":"+(camera.stop_confirmed?"true":"false");
    result+=",\"photo_operation\":"+std::to_string(photo_ticket_)+",\"photo_completed\":"+std::to_string(photo_completed_)+",\"photo_queued\":"+(photo_ready_?"true":"false")+",\"photo_running\":"+(photo_running_?"true":"false")+",\"photo_cancel_requested\":"+(photo_cancel_?"true":"false")+",\"photo_ms\":"+format_number(photo_ms_,8);
    result+=",\"photo_job_bytes\":"+std::to_string(sizeof(PhotoJob))+",\"photo_repository_bytes\":"+std::to_string(sizeof(PhotoRepository));
    result+=",\"display_status\":\""+std::string(status_name(display_status_))+"\",\"display_errors\":"+std::to_string(display_errors_)+",\"updated_pixels\":"+std::to_string(updated_pixels_)+",\"dirty_region\":["+std::to_string(dirty_.x)+","+std::to_string(dirty_.y)+","+std::to_string(dirty_.width)+","+std::to_string(dirty_.height)+"]";
    return result+",\"job_status\":\""+job_status_+"\",\"storage_status\":\""+storage_status_+"\",\"graph_status\":\""+graph_status_+"\",\"operation_id\":"+std::to_string(operation_id_)+",\"work_units\":"+std::to_string(work_units_.load())+",\"graph_units\":"+std::to_string(graph_units_.load())+",\"graph_version\":"+std::to_string(graph_version_)+",\"graph_published\":"+std::to_string(graph_published_)+",\"graph_discarded\":"+std::to_string(graph_discarded_)+",\"save_id\":"+std::to_string(save_id_)+",\"save_completed\":"+std::to_string(completed_save_id_)+",\"save_coalesced\":"+std::to_string(save_coalesced_)+",\"save_writes\":"+std::to_string(save_writes_)+",\"async_storage\":true,\"worker_ms\":"+format_number(worker_ms_,8)+",\"graph_ms\":"+format_number(graph_ms_,8)+",\"storage_ms\":"+format_number(storage_ms_,8)+",\"key_ms\":"+format_number(key_ms_,8)+",\"rendered_frames\":"+std::to_string(rendered_)+",\"skipped_frames\":"+std::to_string(skipped_)+",\"partial_frames\":"+std::to_string(partial_)+"}";
}
}
