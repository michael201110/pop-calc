#include "pc/runtime.hpp"
#include <algorithm>
#include <charconv>
#include <chrono>
#include <limits>
#include <new>

namespace pc {
Status Runtime::request_photo(std::string_view command) {
    photo_policy();
    std::lock_guard<std::mutex> lock(mutex_);
    auto reject=[&](Status result,const char *message) {
        app_.photo_status_=message;app_.message_=message;return result;
    };
    if(shutting_down_||photo_inhibited_)return reject(Status::Blocked,"Photo access blocked");
    if(!photos_||!storage_available_)return reject(Status::Unavailable,"Photo storage unavailable");
    PhotoJob::Operation operation=PhotoJob::Operation::List;
    uint32_t id=0;
    std::string_view number;
    if(command=="photo list") {}
    else if(command.substr(0,11)=="photo view ") {
        operation=PhotoJob::Operation::View;number=command.substr(11);
    }
    else if(command.substr(0,13)=="photo verify ") {
        operation=PhotoJob::Operation::Verify;number=command.substr(13);
    } else if(command.substr(0,21)=="photo delete confirm ") {
        operation=PhotoJob::Operation::Delete;number=command.substr(21);
    } else return reject(Status::Invalid,"Invalid photo request");
    if(operation!=PhotoJob::Operation::List) {
        auto result=std::from_chars(number.data(),number.data()+number.size(),id);
        if(number.empty()||result.ec!=std::errc{}||result.ptr!=number.data()+number.size()||!id)
            return reject(Status::Invalid,"Invalid photo identity");
    }
    if(photo_ready_||photo_running_||photo_finished_)
        return reject(Status::Blocked,"Photo worker busy / AC cancels");
    if(photo_ticket_==std::numeric_limits<uint64_t>::max())
        return reject(Status::Blocked,"Photo operation limit / restart");
    if(allocation_gate_&&!allocation_gate_(sizeof(PhotoJob)))
        return reject(Status::Unavailable,"Photo job memory unavailable");
    std::unique_ptr<PhotoJob> next;
#if defined(__cpp_exceptions)
    try {
#endif
        next.reset(new(std::nothrow) PhotoJob);
        // Reserve the worker's short error messages before accepting a request.
        if(next)next->message.reserve(256);
#if defined(__cpp_exceptions)
    } catch(const std::bad_alloc &) {return reject(Status::Unavailable,"Photo job memory unavailable");}
#endif
    if(!next)return reject(Status::Unavailable,"Photo job memory unavailable");
    next->operation=operation;next->id=id;next->ticket=++photo_ticket_;next->epoch=photo_epoch_;
    photo_job_=std::move(next);photo_cancel_=false;photo_ready_=true;
    if(operation==PhotoJob::Operation::View)app_.clear_photo_preview();
    app_.photo_busy_=true;app_.photo_status_="Queued / AC cancels";
    if(storage_wake_)storage_wake_(storage_context_);
    return Status::Ok;
}

bool Runtime::photo_once() {
    {
        std::lock_guard<std::mutex> lock(mutex_);
        // The existing one storage worker serializes photo and session I/O.
        // A second caller also cannot enter while either operation is active.
        if(!photo_ready_||photo_running_||photo_finished_||storage_running_||storage_finished_||!photos_)
            return false;
        if(storage_ready_&&photo_last_serviced_)return false;
        photo_ready_=false;photo_running_=true;photo_last_serviced_=true;
    }
    auto begin=std::chrono::steady_clock::now();
    auto &job=*photo_job_;
#if defined(__cpp_exceptions)
    try {
#endif
    if(photo_cancel_.load()) {
        job.result=Status::Blocked;job.message="Cancelled before storage operation";
    } else {
        if(job.operation==PhotoJob::Operation::View) {
            std::string bytes;job.result=photos_->read(job.id,bytes);
            if(job.result==Status::Ok) {
                if(allocation_gate_&&!allocation_gate_(320u*240u*2u+8192u)) {
                    job.result=Status::Unavailable;job.message="Photo preview memory unavailable";
                } else {
                    auto raw=new(std::nothrow) JpegPreview;
                    if(!raw) {job.result=Status::Unavailable;job.message="Photo preview memory unavailable";}
                    else {
                        job.preview.reset(raw);
                        auto decoded=decode_jpeg_preview(bytes,*job.preview,{},&photo_cancel_,worker_pause_);
                        job.result=decoded.status;
                        switch(decoded.error) {
                        case JpegPreviewError::Unsupported:job.message="Image encoding unsupported / baseline JPEG viewer";break;
                        case JpegPreviewError::Cancelled:job.message="Photo view cancelled";break;
                        case JpegPreviewError::TimedOut:job.message="Photo decode timed out / use a smaller image";break;
                        case JpegPreviewError::OutOfMemory:job.message="Photo preview memory unavailable";break;
                        case JpegPreviewError::ResourceLimit:job.message="Photo preview resource limit";break;
                        case JpegPreviewError::Invalid:job.message="JPEG could not be decoded";break;
                        default:break;
                        }
                        if(job.result!=Status::Ok)job.preview.reset();
                    }
                }
            }
        }
        else if(job.operation==PhotoJob::Operation::Verify)job.result=photos_->verify(job.id);
        else if(job.operation==PhotoJob::Operation::Delete) {
            // Once committed, deletion is not undone by a late UI cancellation.
            job.result=photos_->erase(job.id);job.committed=job.result==Status::Ok;
        } else job.result=Status::Ok;
        if(job.result==Status::Ok)job.result=photos_->list(job.catalog);
        if(job.result==Status::Ok)job.result=photos_->capacity(job.capacity);
        job.recovery=photos_->recovery_required();
        if(job.result!=Status::Ok) {
            if(job.message.empty())job.message=std::string(job.committed?"Delete committed / refresh failed: ":"Photo storage ")+status_name(job.result)+": "+photos_->last_error();
        }
        else job.message=job.recovery?"Recovered catalog / READ ONLY / export for recovery":
                         job.operation==PhotoJob::Operation::Delete?"Photo deleted":
                         job.operation==PhotoJob::Operation::View?"JPEG preview / original file preserved":
                         job.operation==PhotoJob::Operation::Verify?"Stored JPEG checksum verified":"Photo list loaded";
    }
#if defined(__cpp_exceptions)
    } catch(const std::bad_alloc &) {
        job.result=Status::Unavailable;job.message="Photo memory limit";
    } catch(...) {
        job.result=Status::IoError;job.message="Photo storage error / refresh to recover";
    }
#endif
    {
        std::lock_guard<std::mutex> lock(mutex_);
        photo_ms_=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count();
        photo_running_=false;photo_finished_=true;
    }
    return true;
}

void Runtime::cancel_photos_locked() {
    ++photo_epoch_;photo_cancel_=true;
    if(photo_ready_) {photo_ready_=false;photo_job_.reset();}
    if(app_.photo_busy_)app_.photo_status_=photo_running_?"Cancelling / storage operation may finish":"Cancelled";
    app_.photo_busy_=false;app_.photo_delete_pending_=false;
}

void Runtime::collect_photos_locked() {
    if(!photo_finished_)return;
    auto &job=*photo_job_;
    if(job.operation==PhotoJob::Operation::Delete)app_.clear_photo_preview();
    bool visible=!shutting_down_&&!app_.restricted_&&app_.power_.state()==PowerState::Active&&app_.page_==Page::Photos;
    if(visible&&job.epoch==photo_epoch_&&!photo_cancel_) {
        if(job.result==Status::Ok) {
            app_.photo_catalog_=std::move(job.catalog);app_.photo_capacity_=job.capacity;
            if(app_.photo_catalog_.count)app_.photo_selected_=std::min(app_.photo_selected_,app_.photo_catalog_.count-1);
            else app_.photo_selected_=0;
            if(job.operation==PhotoJob::Operation::View&&job.preview) {
                auto index=std::size_t(0);
                while(index<app_.photo_catalog_.count&&app_.photo_catalog_.entries[index].id!=job.id)++index;
                if(index<app_.photo_catalog_.count) {
                    app_.photo_selected_=index;
                    if(!app_.set_photo_preview(std::move(job.preview),job.id))job.message="Photo preview rejected";
                }
            }
        } else if(job.operation==PhotoJob::Operation::Delete) {
            // An I/O acknowledgement can be lost after an atomic commit. Never
            // retain selectable entries whose deletion outcome is uncertain.
            app_.photo_catalog_={};app_.photo_capacity_={};
        }
        app_.photo_status_=job.message.substr(0,112);app_.message_=app_.photo_status_;app_.photo_busy_=false;
    } else if(job.operation==PhotoJob::Operation::Delete) {
        // Do not show an entry that a committed delete has already removed.
        app_.photo_catalog_={};app_.photo_capacity_={};
        if(visible)app_.photo_status_=job.committed?"Delete committed before cancellation / AC refreshes":"Deletion cancelled; outcome may require refresh / AC";
    }
    photo_completed_=job.ticket;photo_finished_=false;photo_job_.reset();
    if(storage_ready_&&storage_wake_)storage_wake_(storage_context_);
}

void Runtime::photo_policy() {
    bool disabled=shutting_down_||app_.restricted_||app_.power_.state()!=PowerState::Active;
    std::lock_guard<std::mutex> lock(mutex_);
    if(disabled&&!photo_inhibited_)cancel_photos_locked();
    photo_inhibited_=disabled;
    if(disabled)app_.clear_photo_preview();
    if(app_.restricted_) {
        app_.clear_photo_preview();
        app_.photo_catalog_={};app_.photo_capacity_={};app_.photo_selected_=0;
        app_.photo_status_="Photo access blocked";
    }
}
} // namespace pc
