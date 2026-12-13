#include "peripheral_bench.hpp"
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_log.h"
#include <algorithm>

namespace {
constexpr const char *tag = "peripheral-bench";
// Cross-checked against Rev2 netlist U1.53/54 -> U11.6/5, U1.79/80
// <- U13/U12 active-low outputs, and U1.77 <- BAT_SENSE.
constexpr auto in1 = GPIO_NUM_26;
constexpr auto in2 = GPIO_NUM_27;
constexpr auto deployed_n = GPIO_NUM_51;
constexpr auto retracted_n = GPIO_NUM_52;
const char *reason_name(pc::BenchMotionGuard::Stop reason) {
    using S = pc::BenchMotionGuard::Stop;
    switch(reason) {
    case S::None: return "none";
    case S::Manual: return "manual stop";
    case S::Target: return "target Hall asserted";
    case S::Timeout: return "operator travel limit";
    case S::StaleService: return "application heartbeat lost";
    case S::ConflictingLimits: return "both Hall limits asserted";
    case S::Clock: return "clock regression";
    }
    return "unknown";
}
}

bool PeripheralBenchMotor::low() {
    // Do not short-circuit: try BOTH low commands even if one failed.
    const auto a = gpio_set_level(in1, 0);
    const auto b = gpio_set_level(in2, 0);
    const bool ok = a == ESP_OK && b == ESP_OK && gpio_get_level(in1) == 0 && gpio_get_level(in2) == 0;
    if (!ok) output_fault_ = true;
    return ok;
}

bool PeripheralBenchMotor::initialize() {
    if (ready_ || timer_) return false;
    const auto a = gpio_set_level(in1, 0);
    const auto b = gpio_set_level(in2, 0);
    if (a != ESP_OK || b != ESP_OK) return false;
    gpio_config_t outs{};
    outs.pin_bit_mask = (1ULL << in1) | (1ULL << in2);
    outs.mode = GPIO_MODE_INPUT_OUTPUT; // allow command-level readback
    outs.pull_down_en = GPIO_PULLDOWN_ENABLE;
    if (gpio_config(&outs) != ESP_OK || !low()) return false;
    gpio_config_t inputs{};
    inputs.pin_bit_mask = (1ULL << deployed_n) | (1ULL << retracted_n);
    inputs.mode = GPIO_MODE_INPUT;
    if (gpio_config(&inputs) != ESP_OK) return false;
    esp_timer_create_args_t args{};
    args.callback = timer_callback;
    args.arg = this;
    args.dispatch_method = ESP_TIMER_TASK;
    args.name = "camera-bench";
    if (esp_timer_create(&args, &timer_) != ESP_OK) return false;
    // No motor movement depends solely on the application/render loop.
    if (esp_timer_start_periodic(timer_, 5000) != ESP_OK) return false;
    ready_ = true;
    return true;
}

void PeripheralBenchMotor::timer_callback(void *context) {
    static_cast<PeripheralBenchMotor *>(context)->service(false);
}

void PeripheralBenchMotor::service(bool heartbeat) {
    portENTER_CRITICAL(&mux_);
    if (guard_.poll(uint64_t(esp_timer_get_time()), !gpio_get_level(retracted_n),
                    !gpio_get_level(deployed_n), heartbeat))
        low();
    portEXIT_CRITICAL(&mux_);
}

bool PeripheralBenchMotor::arm(bool in1_extends, unsigned maximum_ms) {
    if (!ready_) return false;
    portENTER_CRITICAL(&mux_);
    // A re-arm can never change the motor's direction while it is energized.
    const bool ok = !guard_.moving() && !output_fault_ && low() &&
                    guard_.arm(in1_extends, maximum_ms, !gpio_get_level(retracted_n), !gpio_get_level(deployed_n));
    portEXIT_CRITICAL(&mux_);
    return ok;
}

void PeripheralBenchMotor::disarm() {
    if (!ready_) return;
    portENTER_CRITICAL(&mux_);
    guard_.disarm();
    low();
    portEXIT_CRITICAL(&mux_);
}

pc::Status PeripheralBenchMotor::sample(pc::CameraMotorInputs &out) {
    if (!ready_) return pc::Status::Unavailable;
    portENTER_CRITICAL(&mux_);
    out = {};
    out.retracted = !gpio_get_level(retracted_n);
    out.deployed = !gpio_get_level(deployed_n);
    if (guard_.poll(uint64_t(esp_timer_get_time()), out.retracted, out.deployed, true)) low();
    // On this BOARD the DRV8837 has no fault output, no current monitor,
    // and no controller-connected MOTOR_3V0 rail monitor. The bench operator
    // must independently verify them. power_good is a supervised permission
    // bit here, NOT a measured rail or independent safety feedback.
    out.power_good = guard_.armed() && !output_fault_;
    out.driver_fault = guard_.fault() || output_fault_;
    portEXIT_CRITICAL(&mux_);
    return pc::Status::Ok;
}

pc::Status PeripheralBenchMotor::drive(pc::CameraDrive command) {
    if (!ready_) return pc::Status::Unavailable;
    portENTER_CRITICAL(&mux_);
    pc::Status result = pc::Status::IoError;
    if (command == pc::CameraDrive::Stop) {
        guard_.stop();
        if (low()) result = pc::Status::Ok;
    } else if (!guard_.moving() && !output_fault_ && low() &&
               guard_.start(command, uint64_t(esp_timer_get_time()), !gpio_get_level(retracted_n), !gpio_get_level(deployed_n))) {
        const bool a = guard_.drive_in1(), b = guard_.drive_in2();
        auto pin = a ? in1 : in2;
        if (a != b && gpio_set_level(pin, 1) == ESP_OK && gpio_get_level(in1) == int(a) && gpio_get_level(in2) == int(b)) {
            result = pc::Status::Ok;
        } else {
            output_fault_ = true;
            guard_.disarm();
            low();
        }
    } else {
        // A refused command is always de-energized and needs manual re-arm.
        guard_.disarm();
        low();
        result = pc::Status::Blocked;
    }
    portEXIT_CRITICAL(&mux_);
    return result;
}

void PeripheralBenchMotor::report() {
    if (!ready_) { ESP_LOGW(tag, "Motor GPIO/timer unavailable"); return; }
    portENTER_CRITICAL(&mux_);
    const int r = gpio_get_level(retracted_n), d = gpio_get_level(deployed_n);
    const int a = gpio_get_level(in1), b = gpio_get_level(in2);
    const bool armed = guard_.armed(), moving = guard_.moving(), used = guard_.consumed(), fault = output_fault_;
    const auto why = guard_.reason();
    portEXIT_CRITICAL(&mux_);
    ESP_LOGI(tag, "Hall raw active-low R=%d D=%d; command logic IN1=%d IN2=%d", r, d, a, b);
    ESP_LOGI(tag, "supervised arming=%d used=%d moving=%d GPIO fault=%d stop=%s", armed, used, moving, fault, reason_name(why));
    ESP_LOGW(tag, "No motor current, rail or obstruction feedback; verify these independently on the open fixture.");
}

void bench_battery_sense() {
    adc_unit_t unit{};
    adc_channel_t channel{};
    esp_err_t result = adc_oneshot_io_to_channel(GPIO_NUM_49, &unit, &channel);
    if (result != ESP_OK || unit != ADC_UNIT_2 || channel != ADC_CHANNEL_0) {
        ESP_LOGE(tag, "GPIO49 mapping mismatch; battery input unavailable");
        return;
    }
    adc_oneshot_unit_handle_t adc = nullptr;
    adc_cali_handle_t calibration = nullptr;
    adc_oneshot_unit_init_cfg_t cfg{};
    cfg.unit_id = unit;
    result = adc_oneshot_new_unit(&cfg, &adc);
    adc_oneshot_chan_cfg_t input{};
    input.atten = ADC_ATTEN_DB_12;
    input.bitwidth = ADC_BITWIDTH_DEFAULT;
    if (result == ESP_OK) result = adc_oneshot_config_channel(adc, channel, &input);
    adc_cali_curve_fitting_config_t cal{};
    cal.unit_id = unit;
    cal.chan = channel;
    cal.atten = input.atten;
    cal.bitwidth = input.bitwidth;
    if (result == ESP_OK) result = adc_cali_create_scheme_curve_fitting(&cal, &calibration);
    int min_mv = 10000, max_mv = 0, total_mv = 0;
    for (int i = 0; i < 16 && result == ESP_OK; ++i) {
        int raw = 0, mv = 0;
        result = adc_oneshot_read(adc, channel, &raw);
        if (result == ESP_OK) result = adc_cali_raw_to_voltage(calibration, raw, &mv);
        if (result == ESP_OK) {
            min_mv = std::min(min_mv, mv);
            max_mv = std::max(max_mv, mv);
            total_mv += mv;
        }
    }
    if (calibration) adc_cali_delete_scheme_curve_fitting(calibration);
    if (adc) adc_oneshot_del_unit(adc);
    if (result != ESP_OK) {
        ESP_LOGW(tag, "Battery ADC/calibration unavailable: %s", esp_err_to_name(result));
        return;
    }
    const int avg = (total_mv + 8) / 16;
    ESP_LOGI(tag, "ADC2 channel 0 input %d mV average (%d..%d); nominal R4/R5 divider estimate %d mV", avg, min_mv, max_mv, 2 * avg);
    ESP_LOGW(tag, "Compare with TP11 and actual pack. This is not state of charge or charger qualification; charging unchanged.");
}
