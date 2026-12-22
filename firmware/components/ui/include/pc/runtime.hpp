#pragma once
#include "pc/ui.hpp"
#include "pc/storage.hpp"
#include "pc/transport.hpp"
#include "pc/camera_motion.hpp"
#include "pc/photos.hpp"
#include "pc/side_button.hpp"
#include <atomic>
#include <memory>
#include <mutex>
namespace pc {
// UI owns Application; compute and storage each have one bounded platform worker.
class Runtime {
    struct GraphJob {
        std::array<std::string,4> functions;
        std::array<bool,4> visible{};
        Environment environment;
        Viewport viewport;
        std::array<GraphData,4> data{};
        uint64_t version=0;
        std::string key;
    };
    Application app_;
    SidePowerButton side_button_{false};
    bool side_button_initialized_=false, side_power_qualified_=false, side_managed_=false;
    int power_menu_=-1; // Cancel is the safe initial choice.
    void draw_power_menu(Framebuffer &);
    Status apply_side_power(PowerState,uint64_t now);
    struct ScreenFade { unsigned from=255,to=255; uint64_t since=0; } screen_fade_;
    unsigned screen_level(uint64_t now) const;
    uint64_t startup_since_=0;
    bool startup_pending_=false,startup_running_=false;
    void stop_startup() { startup_pending_=startup_running_=false; }
    void draw_startup(Framebuffer &,unsigned elapsed);
    SessionJournal *journal_;
    ExamPolicy *exam_policy_ = nullptr;
    ModeStore *mode_store_ = nullptr;
    bool exam_workers_drained_ = false;
    UnavailableCameraMotor unavailable_camera_;
    CameraMotion camera_motion_;
    uint64_t camera_now_=0;
    struct PhotoJob {
        enum class Operation {List,Verify,Delete,View} operation=Operation::List;
        uint32_t id=0;
        uint64_t ticket=0,epoch=0;
        PhotoCatalog catalog{};
        PhotoCapacity capacity{};
        std::shared_ptr<JpegPreview> preview;
        Status result=Status::Unavailable;
        std::string message;
        bool committed=false,recovery=false;
    };
    PhotoRepository *photos_=nullptr; // Single storage worker; never touched by render/input.
    std::unique_ptr<PhotoJob> photo_job_;
    bool photo_ready_=false,photo_running_=false,photo_finished_=false,photo_inhibited_=false,photo_last_serviced_=false;
    std::atomic<bool> photo_cancel_{false};
    uint64_t photo_epoch_=0,photo_ticket_=0,photo_completed_=0;
    double photo_ms_=0;
    std::mutex mutex_;
    std::unique_ptr<Application> job_;
    std::string job_command_,job_status_="idle",storage_status_="not loaded",saved_,observed_;
    std::atomic<bool> cancel_{false},graph_cancel_{false};
    std::atomic<unsigned> work_units_{0},graph_units_{0};
    bool worker_available_=true,storage_available_=true;
    bool ready_=false,running_=false,finished_=false,shutting_down_=false;
    uint64_t generation_=0,job_generation_=0,changed_ms_=0,last_attempt_ms_=0;
    uint64_t next_operation_=0,operation_id_=0,replacement_id_=0,replacement_generation_=0;
    std::string replacement_;
    std::unique_ptr<GraphJob> graph_pending_,graph_completed_;
    bool graph_running_=false,graph_resume_=false;
    std::string graph_desired_,graph_cached_,graph_status_="idle";
    uint64_t graph_version_=0,graph_published_=0,graph_discarded_=0;
    std::string storage_pending_,storage_active_,storage_completed_,save_request_error_;
    bool has_saved_=false;
    bool storage_ready_=false,storage_running_=false,storage_finished_=false;
    Status storage_result_=Status::Unavailable;
    uint64_t save_id_=0,active_save_id_=0,completed_save_id_=0,save_coalesced_=0,save_writes_=0;
    double worker_ms_=0,graph_ms_=0,storage_ms_=0,key_ms_=0;
    std::string previous_visual_,previous_header_;
    struct UiMotion {
        Page page=Page::Home;
        int grid=0, slot=0;
        int focus_x=22, focus_y=92, from_x=22, from_y=92;
        int slide_x=0, slide_y=0, shown_x=0, shown_y=0;
        uint64_t started=0, focus_started=0;
        unsigned duration=0, focus_duration=0;
        bool primed=false, eligible=false, enabled=true;
    } ui_motion_;
    bool ui_clock_ready_=false;
    void track_ui_motion();
    const uint16_t *previous_buffer_=nullptr;
    int previous_width_=0,previous_height_=0;
    unsigned rendered_=0,skipped_=0,partial_=0;
    Display *display_=nullptr;
    Region dirty_;
    Status display_status_=Status::Unavailable;
    uint64_t display_errors_=0,updated_pixels_=0;
    bool display_retry_=false;
    unsigned display_retry_attempts_=0;
    void (*worker_pause_)()=nullptr;
    void (*compute_wake_)(void *)=nullptr;
    void (*storage_wake_)(void *)=nullptr;
    void *compute_context_=nullptr,*storage_context_=nullptr;
    bool (*allocation_gate_)(std::size_t)=nullptr;
    void collect();
    void camera_policy();
    void photo_policy();
    Status request_photo(std::string_view);
    bool photo_once();
    void collect_photos_locked(); // caller holds mutex_; UI owner only
    void cancel_photos_locked();
    void requests();
    void schedule_graph();
    std::string graph_key() const;
    bool create_job(std::string_view,uint64_t id=0);
  public:
    explicit Runtime(bool simulation=false,SessionJournal *journal=nullptr,bool development_user_data=false,CameraMotorBackend *camera_backend=nullptr,PhotoRepository *photos=nullptr,CameraMotionLimits camera_limits={}):app_(simulation),journal_(journal),camera_motion_(camera_backend?*camera_backend:unavailable_camera_,camera_limits),photos_(photos) {
        if(development_user_data)app_.restricted_=false;
        app_.background_graphs(true);
    }
    Application &application() {return app_;}
    const Application &application() const {return app_;}
    // Bind before start() and keep both objects alive through the UI loop.
    void attach_exam_policy(ExamPolicy &policy, ModeStore &store) {
        exam_policy_ = &policy;
        mode_store_ = &store;
    }
    Status start();
    bool exam_requested() const { return app_.exam_requested_; }
    bool restricted() const { return app_.restricted_; }
    bool exam_indicator_ready();
    void set_exam_indicator_health(bool healthy) { app_.exam_led_healthy_ = healthy; }
    Status command(std::string_view);
    void key(const KeyEvent &);
    // UI owner only; enable only with a working, qualified display path.
    void qualify_side_power() { side_power_qualified_=true; }
    // Returns true for a completed gesture, with its operation status.
    bool side_button_sample(bool high,uint64_t now_ms,Status &outcome);
    PowerState power_state() const { return app_.power_.state(); }
    bool submit(std::string_view);
    bool replace(std::string_view);
    void cancel();
    bool work_once();
    bool storage_once();
    bool storage_pending();
    Status request_save();
    Status save(); // isolated synchronous service for boot/tests only; refuses overlap
    void set_worker_available(bool value) {std::lock_guard<std::mutex> lock(mutex_);worker_available_=value;}
    void set_storage_available(bool value) {std::lock_guard<std::mutex> lock(mutex_);storage_available_=value;}
    void set_wakers(void (*compute)(void *),void *compute_context,void (*storage)(void *),void *storage_context) {
        compute_wake_=compute;compute_context_=compute_context;storage_wake_=storage;storage_context_=storage_context;
    }
    void set_worker_pause(void (*pause)()) {worker_pause_=pause;} // set before starting workers
    void set_allocation_gate(bool (*gate)(std::size_t)) {allocation_gate_=gate;}
    void update(uint64_t now_ms);
    void shutdown(); // then join compute worker and drain/join storage worker
    bool render(Framebuffer &,bool force=false);
    void begin_startup();
    bool display_fading(uint64_t now) const {
        return ui_motion_.enabled && screen_fade_.from!=screen_fade_.to &&
               (now<screen_fade_.since || now-screen_fade_.since<160);
    }
    bool ui_motion_active() const {
        return ui_motion_.duration!=0||ui_motion_.focus_duration!=0||startup_pending_||
               startup_running_||display_fading(camera_now_);
    }
    void set_ui_motion(bool enabled) {
        if(ui_motion_.enabled!=enabled){ui_motion_.enabled=enabled;ui_motion_.primed=false;if(!enabled)stop_startup();}
    }
    Status display_status() const { return display_status_; }
    std::string json();
    void input_fault(Status);
    void attach_display(Display *display) {display_=display;display_retry_=true;display_retry_attempts_=0;}
    Region dirty_region() const {return dirty_;}
};
}
