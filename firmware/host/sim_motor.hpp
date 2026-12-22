#pragma once
#include "pc/runtime.hpp"
#include <chrono>
// Host-only simulated camera carriage: the firmware Camera app still runs the
// full CameraMotion state machine (endpoints, timeouts, inhibit policy); this
// backend just moves a virtual carriage at 4 mm/s between 0 and 8 mm.
class SimulatedCameraMotor final : public pc::CameraMotorBackend {
    double position_ = 0.0;
    int direction_ = 0;
    using Clock = double (*)();
    static double wall_seconds() {
        return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    }
    Clock clock_;
    double last_;
    void advance() {
        const auto now = clock_();
        double dt = now - last_;
        last_ = now;
        if (dt < 0.0) dt = 0.0;
        if (dt > 1.0) dt = 1.0;
        if (direction_) {
            position_ += direction_ * dt * 4.0; // full 8 mm travel in 2 s (< travel_ms)
            // Sampling twice at the same tick must not stop a new drive
            // simply because it has not moved off its *origin* yet.
            if (direction_ < 0 && position_ <= 0.0) { position_ = 0.0; direction_ = 0; }
            else if (direction_ > 0 && position_ >= 8.0) { position_ = 8.0; direction_ = 0; }
        }
    }
  public:
    explicit SimulatedCameraMotor(Clock clock=wall_seconds) : clock_(clock), last_(clock()) {}
    pc::Status sample(pc::CameraMotorInputs &in) override {
        advance();
        in.retracted = position_ <= 0.001;
        in.deployed = position_ >= 7.999;
        in.obstruction = in.driver_fault = false;
        in.power_good = true;
        return pc::Status::Ok;
    }
    pc::Status drive(pc::CameraDrive d) override {
        advance();
        direction_ = d == pc::CameraDrive::Extend ? 1 : d == pc::CameraDrive::Retract ? -1 : 0;
        return pc::Status::Ok;
    }
    double position_mm() const override { return position_; }
};
