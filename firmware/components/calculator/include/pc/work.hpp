#pragma once
#include <atomic>
#include <chrono>
namespace pc {
// Worker-local cancellation context. Foreground calculations have no token.
inline thread_local const std::atomic<bool> *work_cancellation=nullptr;
inline thread_local std::atomic<unsigned> *work_progress=nullptr;
inline thread_local void (*work_pause)()=nullptr;
inline thread_local std::chrono::steady_clock::time_point work_deadline{};
inline thread_local bool work_has_deadline=false,work_timed_out=false;
inline thread_local unsigned work_checks=0;
inline bool work_cancelled() {
    if(work_progress)work_progress->fetch_add(1,std::memory_order_relaxed);
    if((++work_checks&31u)==0) {
        if(work_pause)work_pause();
        if(work_has_deadline && std::chrono::steady_clock::now()>=work_deadline)work_timed_out=true;
    }
    return work_timed_out || (work_cancellation && work_cancellation->load(std::memory_order_relaxed));
}
struct WorkScope {
    WorkScope(const std::atomic<bool> &cancel,std::atomic<unsigned> &progress,void (*pause)(),unsigned milliseconds) {
        work_cancellation=&cancel;work_progress=&progress;work_pause=pause;
        work_checks=0;work_timed_out=false;work_has_deadline=true;
        work_deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(milliseconds);
    }
    ~WorkScope() {work_cancellation=nullptr;work_progress=nullptr;work_pause=nullptr;work_has_deadline=false;work_timed_out=false;}
    WorkScope(const WorkScope &)=delete;
};
}
