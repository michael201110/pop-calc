#pragma once

#include "pc/bench_motion_guard.hpp"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"

// Only instantiated by the separately gated serial bench image. No actuation
// at boot and no use in an exam image. The periodic timer is software, not a
// hardware safety interlock.
class PeripheralBenchMotor final : public pc::CameraMotorBackend {
  public:
    bool initialize();
    bool arm(bool in1_extends, unsigned maximum_ms);
    void disarm();
    void report();
    pc::Status sample(pc::CameraMotorInputs &) override;
    pc::Status drive(pc::CameraDrive) override;

  private:
    static void timer_callback(void *);
    void service(bool heartbeat);
    bool low(); // caller holds mux_
    portMUX_TYPE mux_ = portMUX_INITIALIZER_UNLOCKED;
    pc::BenchMotionGuard guard_;
    esp_timer_handle_t timer_ = nullptr;
    bool ready_ = false, output_fault_ = false;
};

// Report measured ADC input only, plus the nominal divider estimate. No
// charger writes, cell detection, state-of-charge or calibration claim.
void bench_battery_sense();
