#include "esp_log.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "pc/storage.hpp"
#include "driver/gpio.h"
#include "pc/runtime.hpp"
#include "esp_heap_caps.h"
#include "esp_chip_info.h"
#include "pc/transport.hpp"
#include <atomic>
#include <charconv>
#include <fcntl.h>
#include <string_view>
#include <unistd.h>
#include "sdkconfig.h"
#include <algorithm>
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
#include "esp_partition.h"
#include <array>
#endif
#ifdef CONFIG_POPCALC_FOCUS_DRIVER
#include "focus_p4.hpp"
#include "pc/focus_geometry.hpp"
#include "pc/side_button.hpp"
#endif
#ifdef CONFIG_POPCALC_SPEAKER_DIAGNOSTIC
#include "esp_err.h"
esp_err_t play_speaker_test();
#endif
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
#include "peripheral_bench.hpp"
#endif
#ifdef CONFIG_POPCALC_STATIONARY_CSI_BENCH
#include "camera_csi_shared.h"
#endif
namespace {
constexpr const char *tag = "popcalc";
std::atomic<unsigned> allocation_failures{0};
std::atomic<std::size_t> last_allocation_size{0};
#ifdef CONFIG_POPCALC_SERIAL_DIAGNOSTICS
void allocation_failed(std::size_t bytes,uint32_t,const char *) {allocation_failures.fetch_add(1,std::memory_order_relaxed);last_allocation_size.store(bytes,std::memory_order_relaxed);}
#endif
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
using TargetModeStore = pc::InitialModeStore;

pc::Status check_pristine_nvs() {
    const auto *partition = esp_partition_find_first(ESP_PARTITION_TYPE_DATA,
                                                      ESP_PARTITION_SUBTYPE_DATA_NVS, "nvs");
    std::array<uint8_t, 256> chunk{};
    if (!partition || partition->encrypted || !partition->size ||
        partition->size % chunk.size())
        return pc::Status::Unavailable;
    for (std::size_t offset = 0; offset < partition->size; offset += chunk.size()) {
        if (esp_partition_read_raw(partition, offset, chunk.data(), chunk.size()) != ESP_OK)
            return pc::Status::IoError;
        if (!std::all_of(chunk.begin(), chunk.end(), [](uint8_t byte) { return byte == 0xff; }))
            return pc::Status::Blocked;
    }
    return pc::Status::Ok;
}
#else
using TargetModeStore = pc::ModeStore;
#endif

class NvsModeStore final : public TargetModeStore {
    static constexpr const char *mode_namespace = "pc_mode";
    static constexpr const char *mode_key = "restricted";
    bool ready_ = false;
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
    // Read before NVS init can recover or repair flash metadata.
    const pc::Status pre_init_nvs_ = check_pristine_nvs();

    pc::Status verify_unused_storage() override {
        if (pre_init_nvs_ != pc::Status::Ok) return pre_init_nvs_;
        if (!ready_) return pc::Status::Unavailable;

        nvs_stats_t stats{};
        if (nvs_get_stats(nullptr, &stats) != ESP_OK) return pc::Status::IoError;
        if (stats.used_entries || stats.namespace_count || !stats.available_entries)
            return pc::Status::Blocked;

        nvs_handle_t handle;
        const auto opened = nvs_open(mode_namespace, NVS_READONLY, &handle);
        if (opened == ESP_OK) {
            nvs_close(handle);
            return pc::Status::Blocked;
        }
        if (opened != ESP_ERR_NVS_NOT_FOUND) return pc::Status::IoError;
        return check_pristine_nvs();
    }

    pc::Status commit_initial_normal_record() override {
        return commit_mode(0);
    }
#endif

    pc::Status commit_mode(uint8_t mode) {
        if (!ready_) return pc::Status::Unavailable;
        nvs_handle_t handle;
        if (nvs_open(mode_namespace, NVS_READWRITE, &handle) != ESP_OK)
            return pc::Status::IoError;
        auto e = nvs_set_u8(handle, mode_key, mode);
        if (e == ESP_OK)
            e = nvs_commit(handle);
        nvs_close(handle);
        return e == ESP_OK ? pc::Status::Ok : pc::Status::IoError;
    }

  public:
    NvsModeStore() {
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
        if (pre_init_nvs_ != pc::Status::Ok) return;
#endif
        ready_ = nvs_flash_init() == ESP_OK;
    } // never auto-erase a failed mode journal
    pc::Status load(bool &flag) override {
        if (!ready_)
            return pc::Status::Unavailable;
        nvs_handle_t handle;
        if (nvs_open(mode_namespace, NVS_READONLY, &handle) != ESP_OK)
            return pc::Status::Unavailable;
        uint8_t raw = 1;
        auto e = nvs_get_u8(handle, mode_key, &raw);
        nvs_close(handle);
        if (e != ESP_OK || raw > 1)
            return pc::Status::Unavailable;
        flag = raw != 0;
        return pc::Status::Ok;
    }
    pc::Status commit_restricted() override {
        return commit_mode(1);
    }
};
// D50 is active high. Preload low and read the pin back to catch GPIO
// configuration or drive faults. The heartbeat also distinguishes a live
// UI loop from an output stuck high after a fault.
#ifdef CONFIG_POPCALC_EXAM_INDICATOR
class ExamIndicator {
    static constexpr auto pin = static_cast<gpio_num_t>(pc::PinPlan::exam_led);
    static constexpr auto radio_reset = static_cast<gpio_num_t>(pc::PinPlan::module_radio_reset);
    bool led_healthy_ = false;
    bool reset_ready_ = false;

    bool drive_led(bool level) {
        if (!led_healthy_) return false;
        led_healthy_ = gpio_set_level(pin, level) == ESP_OK && gpio_get_level(pin) == int(level);
        if (!led_healthy_) gpio_set_level(pin, 0);
        return led_healthy_;
    }

  public:
    bool initialize() {
        gpio_config_t config{};
        config.pin_bit_mask = 1ULL << pc::PinPlan::exam_led;
        config.mode = GPIO_MODE_INPUT_OUTPUT;
        led_healthy_ = gpio_set_level(pin, 0) == ESP_OK &&
                       gpio_config(&config) == ESP_OK && gpio_get_level(pin) == 0;

        // GPIO54 is reserved for the Waveshare module's C6 reset.
        // Open drain releases the module's pull-up in normal operation.
        config.pin_bit_mask = 1ULL << pc::PinPlan::module_radio_reset;
        config.mode = GPIO_MODE_INPUT_OUTPUT_OD;
        reset_ready_ = gpio_set_level(radio_reset, 1) == ESP_OK && gpio_config(&config) == ESP_OK;
        return led_healthy_ && reset_ready_;
    }
    bool update(bool restricted, bool confirmed, uint64_t now_ms) {
        const bool reset_output_ok = reset_ready_ &&
                                     gpio_set_level(radio_reset, restricted ? 0 : 1) == ESP_OK;
        const bool radio_held = restricted && reset_output_ok && gpio_get_level(radio_reset) == 0;
        const auto phase_ms = now_ms % 2000;
        const bool level = confirmed && radio_held &&
                           (phase_ms < 160 || (phase_ms >= 320 && phase_ms < 480));
        const bool drive_ok = drive_led(level);
        return drive_ok && reset_output_ok && (!restricted || radio_held);
    }
};
#endif
class NvsSessionStore final : public pc::SessionStore {
  public:
    pc::Status read(unsigned slot,std::string &bytes) override {
        if(slot>1)return pc::Status::Invalid;
        nvs_handle_t h;
        if(nvs_open("pc_session",NVS_READONLY,&h)!=ESP_OK)return pc::Status::Unavailable;
        const char *key=slot?"slot1":"slot0";size_t size=0;
        auto e=nvs_get_blob(h,key,nullptr,&size);
        if(e!=ESP_OK || size>max_bytes) {nvs_close(h);return pc::Status::Invalid;}
        bytes.resize(size);e=nvs_get_blob(h,key,bytes.data(),&size);nvs_close(h);
        return e==ESP_OK?pc::Status::Ok:pc::Status::IoError;
    }
    pc::Status write(unsigned slot,std::string_view bytes) override {
        if(slot>1 || bytes.size()>max_bytes)return pc::Status::Invalid;
        nvs_handle_t h;
        if(nvs_open("pc_session",NVS_READWRITE,&h)!=ESP_OK)return pc::Status::Unavailable;
        auto e=nvs_set_blob(h,slot?"slot1":"slot0",bytes.data(),bytes.size());
        if(e==ESP_OK)e=nvs_commit(h);
        nvs_close(h);
        return e==ESP_OK?pc::Status::Ok:pc::Status::IoError;
    }
};
struct Worker {
    pc::Runtime *runtime=nullptr;
    TaskHandle_t handle=nullptr;
    bool storage=false;
    std::atomic<bool> stop{false},done{false};
    std::atomic<unsigned> stack_free{0};
};
void wake_worker(void *context) {auto &worker=*static_cast<Worker *>(context);if(worker.handle)xTaskNotifyGive(worker.handle);}
void worker_entry(void *context) {
    auto &worker=*static_cast<Worker *>(context);
    for(;;) {
        worker.stack_free=unsigned(uxTaskGetStackHighWaterMark(nullptr));
        ulTaskNotifyTake(pdTRUE,portMAX_DELAY);
        while(worker.storage?worker.runtime->storage_once():worker.runtime->work_once()) {worker.stack_free=unsigned(uxTaskGetStackHighWaterMark(nullptr));}
        if(worker.stop)break;
    }
    worker.done=true;vTaskDelete(nullptr);
}
void computation_yield() {vTaskDelay(1);}
bool allocation_allowed(std::size_t bytes) {return heap_caps_get_largest_free_block(MALLOC_CAP_8BIT)>bytes+16384;}
void diagnostics(pc::Runtime &runtime,Worker &compute,Worker &storage,pc::Framebuffer &frame,pc::Status keyboard,bool panel_active) {
    esp_chip_info_t chip{};esp_chip_info(&chip);
#ifdef CONFIG_ESP32P4_SELECTS_REV_LESS_V3
    const char *profile="legacy";
#else
    const char *profile="rev3";
#endif
    ESP_LOGI(tag,"firmware=0.1.0-phase14 profile=%s IDF=%s silicon_revision=%d cores=%d framebuffer=%dx%d keyboard=%s headless=%d physical_panel=%d charging=hardware-controlled status=unknown",
        profile,esp_get_idf_version(),chip.revision,chip.cores,frame.width(),frame.height(),pc::status_name(keyboard),!panel_active,panel_active);
    ESP_LOGI(tag,"heap internal free=%u min=%u largest=%u PSRAM free=%u total=%u UI_stack_free=%u compute_stack_free=%u storage_stack_free=%u",
        unsigned(heap_caps_get_free_size(MALLOC_CAP_INTERNAL)),unsigned(heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL)),unsigned(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL)),
        unsigned(heap_caps_get_free_size(MALLOC_CAP_SPIRAM)),unsigned(heap_caps_get_total_size(MALLOC_CAP_SPIRAM)),unsigned(uxTaskGetStackHighWaterMark(nullptr)),
        compute.stack_free.load(),storage.stack_free.load());
    ESP_LOGI(tag,"allocation_failures=%u last_request=%u",allocation_failures.load(),unsigned(last_allocation_size.load()));
    ESP_LOGI(tag,"runtime=%s",runtime.json().c_str());
}
class SerialDiagnostics {
    std::string line_;
    bool overflow_=false,ready_=false;
  public:
    bool initialize() {
        const int flags=fcntl(STDIN_FILENO,F_GETFL,0);
        ready_=flags>=0 && fcntl(STDIN_FILENO,F_SETFL,flags|O_NONBLOCK)==0;
        return ready_;
    }
    bool poll(std::string &command) {
        if(!ready_)return false;
        for(int count=0;count<32;++count) {
            char c;if(read(STDIN_FILENO,&c,1)!=1)return false;
            if(c=='\r' || c=='\n') {
                if(line_.empty() && !overflow_)continue;
                command=overflow_?"invalid oversized diagnostic command":std::move(line_);line_.clear();overflow_=false;return true;
            }
            if(c=='\b' || c=='\x7f') {
                if(!overflow_ && !line_.empty())line_.pop_back();
                continue;
            }
            if(line_.size()<512 && c>=' ' && c<='~')line_+=c;else overflow_=true;
        }
        return false;
    }
};
#ifdef CONFIG_POPCALC_SERIAL_DIAGNOSTICS
int decimal_argument(std::string_view command,std::string_view prefix,int low,int high) {
    if(command.size()<prefix.size() || command.substr(0,prefix.size())!=prefix) return -1;
    command.remove_prefix(prefix.size());
    int value=0;
    auto end=command.data()+command.size();
    const auto result=std::from_chars(command.data(),end,value);
    return result.ec==std::errc{} && result.ptr==end && value>=low && value<=high ? value : -1;
}
void serial_result(const pc::Application &application) {
    const auto &result=application.result();
    ESP_LOGI(tag,"result=%s",result.empty()?"<empty>":result.c_str());
    if(!application.message().empty())
        ESP_LOGI(tag,"message=%s",application.message().c_str());
}
void serial_matrix(pc::Status scan,const std::array<bool,49> &raw) {
    char bits[50]{};
    for(unsigned i=0;i<raw.size();++i)bits[i]=raw[i]?'1':'0';
    if(scan==pc::Status::Ok)ESP_LOGI(tag,"matrix=OK SW1..SW49=%s",bits);
    else ESP_LOGI(tag,"matrix=%s",pc::status_name(scan));
}
#endif
} // namespace
extern "C" void app_main() {
    pc::BoardConfig config;
#ifdef CONFIG_POPCALC_MATRIX_QUALIFIED
    config.matrix_qualified=true;
#endif
    static pc::Board board(config);
    auto initialized=board.init();
    NvsModeStore mode_store;
    pc::ExamPolicy policy;
#ifdef CONFIG_POPCALC_EXAM_INDICATOR
    ExamIndicator exam_indicator;
    const bool exam_indicator_initialized = exam_indicator.initialize();
#endif
    static NvsSessionStore session_store;
    static pc::SessionJournal journal(session_store);
#ifdef CONFIG_POPCALC_DEVELOPMENT_USER_SESSION
    constexpr bool development_user_data=true;
#else
    constexpr bool development_user_data=false;
#endif
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
    static PeripheralBenchMotor bench_motor;
    const bool bench_motor_ready = bench_motor.initialize();
    static pc::Runtime runtime(false,&journal,development_user_data,&bench_motor);
#else
    static pc::Runtime runtime(false,&journal,development_user_data);
#endif
    runtime.attach_exam_policy(policy, mode_store);
    auto storage_status=runtime.start();
#ifdef CONFIG_POPCALC_STATIONARY_CSI_BENCH
    const bool csi_ready = popcalc_csi_prepare() == ESP_OK;
    bool csi_capture_attempted = false;
    ESP_LOGW(tag,"Stationary one-shot CSI backend %s; camera rail held off; no display PHY or motor during capture",csi_ready ? "ready" : "unavailable");
#endif
#ifdef CONFIG_POPCALC_EXAM_INDICATOR
    runtime.set_exam_indicator_health(exam_indicator_initialized);
#endif
    ESP_LOGI(tag,"Calculator runtime started; headless backend; scanner %s; storage %s",pc::status_name(initialized),pc::status_name(storage_status));
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
    ESP_LOGW(tag,"Supervised motor backend %s; no motion at boot, arm once for each measured operation. Capture remains separate.",bench_motor_ready ? "available" : "unavailable");
#else
    ESP_LOGW(tag,"Camera motor backend unavailable; no motor pins, sensor driver or photo capture enabled");
#endif
    ESP_LOGW(tag,"Policy %s; development user data %d; no exam approval / qualified panel / charge telemetry",pc::status_name(policy.persistence()),development_user_data);
    static pc::Framebuffer framebuffer;
#ifdef CONFIG_POPCALC_RENDER_DIAGNOSTIC
    if(!framebuffer.allocate(800,480))ESP_LOGW(tag,"RAM-only rendering unavailable; continuing headless");
#endif
    static pc::HeadlessDisplay display;
    pc::Display *active_display = &display;
    runtime.attach_display(active_display);
#ifdef CONFIG_POPCALC_FOCUS_DRIVER
    static pc::FocusDisplay focus_panel;
    constexpr gpio_num_t side_pin = GPIO_NUM_36;
    gpio_config_t side_config{};
    side_config.pin_bit_mask = 1ULL << side_pin;
    side_config.mode = GPIO_MODE_INPUT;
    const bool side_available = gpio_config(&side_config) == ESP_OK;
#endif
    runtime.set_worker_pause(computation_yield);runtime.set_allocation_gate(allocation_allowed);
    static Worker compute,storage;
    compute.runtime=&runtime;storage.runtime=&runtime;storage.storage=true;
    if(xTaskCreate(worker_entry,"pc_compute",65536,&compute,3,&compute.handle)!=pdPASS) {runtime.set_worker_available(false);ESP_LOGE(tag,"Compute task unavailable");}
    if(xTaskCreate(worker_entry,"pc_storage",16384,&storage,2,&storage.handle)!=pdPASS) {runtime.set_storage_available(false);ESP_LOGE(tag,"Storage task unavailable");}
    runtime.set_wakers(wake_worker,&compute,wake_worker,&storage);
#ifdef CONFIG_POPCALC_FOCUS_QUALIFIED
    auto start_panel = [&](bool cold_start) {
#ifdef CONFIG_POPCALC_FOCUS_COUNTERCLOCKWISE
        constexpr bool clockwise = false;
#else
        constexpr bool clockwise = true;
#endif
        auto status=focus_panel.enable_rails();
        if (status==ESP_OK) status=focus_panel.start(clockwise);
        if (status==ESP_OK) {
            active_display=&focus_panel;
            runtime.attach_display(active_display);
            if (cold_start) runtime.begin_startup();
            runtime.update(uint64_t(esp_timer_get_time()/1000));
            runtime.render(framebuffer,true);
            if (runtime.display_status()==pc::Status::Ok &&
                focus_panel.brightness(CONFIG_POPCALC_FOCUS_START_DUTY)==pc::Status::Ok)
                return true;
        }
        focus_panel.stop();
        active_display=&display;
        runtime.attach_display(active_display);
        ESP_LOGE(tag,"Qualified Focus startup failed (%s); backlight remains dark.",esp_err_to_name(status));
        return false;
    };
    const bool side_power_ready=framebuffer.allocate(pc::focus::landscape_width,pc::focus::landscape_height)
                               && start_panel(true) && side_available;
    if (side_power_ready) runtime.qualify_side_power();
#endif
    pc::Keyboard keyboard;std::array<bool,49> raw{};pc::Status previous_scan=pc::Status::Unavailable;
    uint64_t next_diagnostic=0;SerialDiagnostics serial;
#ifdef CONFIG_POPCALC_SERIAL_DIAGNOSTICS
    heap_caps_register_failed_alloc_callback(allocation_failed);
    if(serial.initialize())ESP_LOGI(tag,"Serial diagnostics ready. Send help followed by Enter.");
    else ESP_LOGW(tag,"Serial input could not be set to non-blocking mode");
#ifdef CONFIG_POPCALC_SPEAKER_DIAGNOSTIC
    ESP_LOGI(tag, "Speaker diagnostic: speaker test");
#endif
#endif
    bool shutdown_requested=false,quiescent=false,workers_stop_sent=false,pattern_active=false;
    bool display_blanked = false;
#ifdef CONFIG_POPCALC_FOCUS_QUALIFIED
    bool wait_for_matrix_release=false, panel_stopped=false;
#endif
    for(;;) {
        auto now=uint64_t(esp_timer_get_time()/1000);
#ifdef CONFIG_POPCALC_FOCUS_QUALIFIED
        if (side_power_ready && !shutdown_requested) {
            const auto before=runtime.power_state();
            pc::Status gesture_status{};
            runtime.side_button_sample(gpio_get_level(side_pin)!=0,now,gesture_status);
            const auto after=runtime.power_state();
            if (after!=pc::PowerState::Active) {
                if (before==pc::PowerState::Active) wait_for_matrix_release=true;
                if (!display_blanked && !runtime.display_fading(now)) {
                    if (!panel_stopped) focus_panel.sleep(true);
                    display_blanked=true;
                }
                // Blank immediately; turn off DSI and rails after pending writes drain.
                if (after==pc::PowerState::Shutdown && !panel_stopped && !runtime.storage_pending()) {
                    if (focus_panel.stop()!=ESP_OK)
                        ESP_LOGE(tag,"Focus shutdown did not fully release panel resources");
                    panel_stopped=true;
                    active_display=&display;
                    runtime.attach_display(active_display);
                }
            } else if (before!=after) {
                bool recovered=false;
                if (panel_stopped) {
                    recovered=start_panel(false);
                } else if (!display_blanked || focus_panel.sleep(false)==pc::Status::Ok) {
                    runtime.update(now);
                    runtime.render(framebuffer,true);
                    recovered=runtime.display_status()==pc::Status::Ok &&
                              focus_panel.brightness(CONFIG_POPCALC_FOCUS_START_DUTY)==pc::Status::Ok;
                }
                if (!recovered) {
                    focus_panel.stop();
                    active_display=&display;
                    runtime.attach_display(active_display);
                }
                panel_stopped=display_blanked=!recovered;
            }
        }
#endif
        const auto power=runtime.power_state();
        const bool keypad_suspended=power==pc::PowerState::Idle || power==pc::PowerState::Shutdown;
        auto scan=shutdown_requested||keypad_suspended?pc::Status::Blocked:board.scan(raw);
        if(scan==pc::Status::Ok) {
#ifdef CONFIG_POPCALC_FOCUS_QUALIFIED
            if (wait_for_matrix_release) {
                keyboard.reset(now);
                if (!display_blanked && std::none_of(raw.begin(),raw.end(),[](bool down){ return down; }))
                    wait_for_matrix_release = false;
            } else
#endif
            keyboard.update(raw,now);
        }
        else if(scan!=previous_scan) {keyboard.reset(now);if (!keypad_suspended)runtime.input_fault(scan);}
        previous_scan=scan;pc::KeyEvent event;
        while(keyboard.pop(event))if(!shutdown_requested)runtime.key(event);
#ifdef CONFIG_POPCALC_SERIAL_DIAGNOSTICS
        std::string command;
        if(serial.poll(command)) {
            if (runtime.exam_requested()) {
                ESP_LOGW(tag, "Exam lock active. Serial application commands blocked.");
            } else if (command == "exam") {
                ESP_LOGW(tag, "Enter exam lock from SET and confirm on the keypad.");
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
            } else if (command == "commission virgin normal" && !shutdown_requested) {
                const auto status = mode_store.commission_normal();
                ESP_LOGI(tag, "First-unit commissioning: %s", pc::status_name(status));
                if (status == pc::Status::Ok)
                    ESP_LOGI(tag, "Install the normal application with NVS preserved. This running session remains restricted.");
#endif
            } else if(command=="help") {
                ESP_LOGI(tag,"Commands: calc EXPRESSION, result, tap 1..49, matrix, diag, diag shutdown");
                ESP_LOGI(tag,"Render commands: pattern 0..7, pattern off.");
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
                ESP_LOGI(tag,"Open-fixture only: motor status; motor stop; motor arm verified in1-extends MS or in2-extends MS (50..2500), then camera extend/retract once; power sense verified.");
#endif
#ifdef CONFIG_POPCALC_STATIONARY_CSI_BENCH
                ESP_LOGI(tag,"Motor disconnected, stationary verified camera only: stationary capture bars verified-24mhz or verified-25mhz; replace bars with scene after the bar test; one capture per restart.");
#endif
#ifdef CONFIG_POPCALC_FIRST_UNIT_COMMISSIONING
                ESP_LOGW(tag,"First-unit bench image: commission virgin normal");
#endif
#ifdef CONFIG_POPCALC_FOCUS_BRINGUP
                ESP_LOGI(tag,"Focus bench: display status, display rails verified, display start verified dcs clockwise|counterclockwise, display backlight verified 5..20, display dark, display stop.");
                ESP_LOGI(tag,"Side button bench: side.");
#endif
            } else if(command=="result")serial_result(runtime.application());
            else if(command=="matrix")serial_matrix(scan,raw);
#ifdef CONFIG_POPCALC_FOCUS_BRINGUP
            else if(command=="side") {
                if (side_available) ESP_LOGI(tag,"Side switch raw=%d (0 pressed, 1 released)",gpio_get_level(side_pin));
                else ESP_LOGW(tag,"Side switch input unavailable");
            }
#endif
            else if(command=="diag")diagnostics(runtime,compute,storage,framebuffer,scan,active_display!=&display);
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
            else if(command=="motor status") bench_motor.report();
            else if(command=="motor stop") {
                bench_motor.disarm();
                runtime.command("camera stop");
                bench_motor.report();
            }
            else if(command.rfind("motor arm verified ",0)==0) {
                if(shutdown_requested || runtime.restricted() || runtime.exam_requested() || runtime.power_state()!=pc::PowerState::Active
#ifdef CONFIG_POPCALC_STATIONARY_CSI_BENCH
                   || csi_capture_attempted || !csi_ready
#endif
                ) {
                    bench_motor.disarm();
                    ESP_LOGW(tag,"Motor arm blocked by application state or the one-shot capture lock");
                } else {
                    const auto one=decimal_argument(command,"motor arm verified in1-extends ",50,2500);
                    const auto two=decimal_argument(command,"motor arm verified in2-extends ",50,2500);
                    if((one>=0 || two>=0) && bench_motor.arm(one>=0,unsigned(one>=0?one:two))) {
                        // Re-establish the already-initialized motion controller's Hall snapshot.
                        // If it is currently idle rather than faulted, acknowledge is a harmless refusal.
                        runtime.command("camera acknowledge");
                        ESP_LOGW(tag,"One supervised operation armed; verify fixture current limit, Hall stops and polarity before camera extend/retract.");
                    } else {
                        bench_motor.disarm();
                        ESP_LOGW(tag,"Not armed (bad argument, conflicting limits or GPIO/active-motion state)");
                    }
                }
            }
            else if(command=="power sense verified") {
                if(shutdown_requested || runtime.restricted() || runtime.exam_requested()) ESP_LOGW(tag,"ADC command blocked by application state");
                else bench_battery_sense();
            }
#endif
#ifdef CONFIG_POPCALC_STATIONARY_CSI_BENCH
            else if(command=="stationary capture bars verified-24mhz" || command=="stationary capture bars verified-25mhz" ||
                    command=="stationary capture scene verified-24mhz" || command=="stationary capture scene verified-25mhz") {
                // Do not permit CSI and motor/camera movement at the same time.
                // The fixture also requires that the motor be physically disconnected.
                bench_motor.disarm();
                runtime.command("camera stop");
                if(!csi_ready || shutdown_requested || runtime.restricted() || runtime.exam_requested() || runtime.power_state()!=pc::PowerState::Active) {
                    ESP_LOGW(tag,"Stationary CSI capture blocked by configuration or policy");
                } else {
                    const bool bars=command.rfind("stationary capture bars ",0)==0;
                    const int mhz=command.find("verified-24mhz")!=std::string::npos?24:25;
                    csi_capture_attempted = true; // never re-arm motor after driver cleanup was attempted
                    ESP_LOGW(tag,"Stationary capture: motor commands disarmed; ensure motor and display PHY physically isolated");
                    const auto result=popcalc_csi_capture_once(mhz,bars);
                    ESP_LOGI(tag,"CSI result: %s. Restart for another capture.",esp_err_to_name(result));
                }
            }
#endif
#ifdef CONFIG_POPCALC_SPEAKER_DIAGNOSTIC
            else if(command=="speaker test" && !shutdown_requested) {
                const auto status = play_speaker_test();
                ESP_LOGI(tag, "speaker test: %s", esp_err_to_name(status));
            }
#endif
#ifdef CONFIG_POPCALC_FOCUS_BRINGUP
            else if(command=="display status") {
                ESP_LOGI(tag,"Focus rails_requested=%d dpi_started=%d. Confirm voltages and video on the fixture.",focus_panel.rails_enabled(),focus_panel.scanning());
            } else if(!shutdown_requested && command=="display rails verified") {
                ESP_LOGI(tag,"Focus rail enable: %s",esp_err_to_name(focus_panel.enable_rails()));
            } else if(!shutdown_requested && (command=="display start verified dcs clockwise" || command=="display start verified dcs counterclockwise")) {
                if(!focus_panel.rails_enabled() || focus_panel.scanning()) {
                    ESP_LOGW(tag,"Enable and measure the logic rails before starting Focus DSI.");
                } else if(!framebuffer.allocate(pc::focus::landscape_width,pc::focus::landscape_height)) {
                    ESP_LOGE(tag,"Unable to allocate the Focus UI framebuffer.");
                    focus_panel.stop();
                } else {
                    const auto result=focus_panel.start(command=="display start verified dcs clockwise");
                    ESP_LOGI(tag,"Focus DSI setup: %s. Backlight remains dark.",esp_err_to_name(result));
                    if(result==ESP_OK) {
                        active_display=&focus_panel;
                        runtime.attach_display(active_display);
                        pattern_active=false;
                        runtime.render(framebuffer,true);
                    }
                }
            } else if(!shutdown_requested && command.rfind("display backlight verified ",0)==0) {
                const auto duty=decimal_argument(command,"display backlight verified ",5,20);
                ESP_LOGI(tag,"Focus backlight: %s",pc::status_name(duty<0?pc::Status::Invalid:focus_panel.brightness(unsigned(duty))));
            } else if(command=="display dark") {
                focus_panel.brightness(0);
            } else if(command=="display stop") {
                active_display=&display;
                runtime.attach_display(active_display);
                pattern_active=false;
                ESP_LOGI(tag,"Focus power down: %s",esp_err_to_name(focus_panel.stop()));
            }
#endif
            else if(command=="pattern off") {pattern_active=false;if(framebuffer.ready())runtime.render(framebuffer,true);}
            else if(command=="display sleep" || command=="display wake") {
                const bool sleep=command=="display sleep";
                ESP_LOGI(tag,"Display sleep/wake=%s",pc::status_name(active_display->sleep(sleep)));
                if(!sleep && framebuffer.ready() && !pattern_active) runtime.render(framebuffer,true);
            }
            else if(command.rfind("brightness ",0)==0) {
                int level=decimal_argument(command,"brightness ",0,100);
                ESP_LOGI(tag,"SIMULATED brightness=%s",pc::status_name(level<0?pc::Status::Invalid:display.brightness(unsigned(level))));
            }
            else if(command=="diag shutdown") {
#ifdef CONFIG_POPCALC_FOCUS_BRINGUP
                focus_panel.stop();
                active_display=&display;
                runtime.attach_display(active_display);
#endif
                runtime.shutdown();shutdown_requested=true;ESP_LOGI(tag,"Quiescing workers/storage");
            }
            else if(!shutdown_requested && command.rfind("tap ",0)==0) {
                int key=decimal_argument(command,"tap ",1,49);
                if(key>=1) {runtime.key({key-1,pc::KeyType::Press,now});runtime.key({key-1,pc::KeyType::Release,now});ESP_LOGI(tag,"Simulated diagnostic SW%d",key);}
                else ESP_LOGW(tag,"Use tap followed by a single switch number from 1 to 49");
            } else if(command.rfind("pattern ",0)==0) {
                int pattern=decimal_argument(command,"pattern ",0,7);
                if(pattern<0)ESP_LOGW(tag,"Use pattern followed by a single pattern number from 0 to 7");
                else if(framebuffer.ready()) {auto begin=esp_timer_get_time();pc::display_pattern(framebuffer,pc::DisplayPattern(pattern));pattern_active=true;ESP_LOGI(tag,"Pattern submit=%s CPU_us=%lld",pc::status_name(active_display->present(framebuffer,0,0,framebuffer.width(),framebuffer.height())),(long long)(esp_timer_get_time()-begin));}
                else ESP_LOGW(tag,"Pattern unavailable: enable RAM render only after memory qualification");
            } else if(!shutdown_requested) {
                const auto status=runtime.command(command);
                ESP_LOGI(tag,"command=%s status=%s",command.c_str(),pc::status_name(status));
                if(command.rfind("calc ",0)==0 || command=="equals")serial_result(runtime.application());
            }
        }
#endif
#ifdef CONFIG_POPCALC_PERIPHERAL_BENCH
        if(shutdown_requested || runtime.restricted() || runtime.exam_requested() || runtime.power_state()!=pc::PowerState::Active)
            bench_motor.disarm();
#endif
        runtime.update(now);
#ifdef CONFIG_POPCALC_EXAM_INDICATOR
        runtime.set_exam_indicator_health(exam_indicator.update(runtime.restricted(),
                                                                  runtime.exam_indicator_ready(), now));
#endif
        if(framebuffer.ready() && !shutdown_requested && !pattern_active && !display_blanked)runtime.render(framebuffer);
        if(shutdown_requested && !quiescent && !runtime.storage_pending()) {
            if(!workers_stop_sent) {compute.stop=true;storage.stop=true;wake_worker(&compute);wake_worker(&storage);workers_stop_sent=true;}
            if((!compute.handle||compute.done) && (!storage.handle||storage.done)) {quiescent=true;ESP_LOGI(tag,"Runtime quiescent; watchdogs/peripheral gates unchanged");}
        }
        if(!runtime.exam_requested() && now>=next_diagnostic && runtime.application().page()==pc::Page::Diagnostics) {next_diagnostic=now+5000;diagnostics(runtime,compute,storage,framebuffer,scan,active_display!=&display);}
        // Let the idle task run even when 5 ms rounds down at 100 Hz.
        const TickType_t loop_delay = pdMS_TO_TICKS(keypad_suspended?20:5);
        vTaskDelay(loop_delay > 0 ? loop_delay : 1);
    }
}
