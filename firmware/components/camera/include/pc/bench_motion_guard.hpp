#pragma once

#include "pc/camera_motion.hpp"
#include <cstdint>

namespace pc {

// Engineering-bench interlock. A qualified operator supplies power/current,
// orientation and travel-limit evidence; this does not replace a current sensor,
// independent hardware end stops or a mechanical obstruction detector.
// The target calls poll() from both the application and an independent timer.
class BenchMotionGuard {
  public:
    enum class Stop { None, Manual, Target, Timeout, StaleService, ConflictingLimits, Clock };

    bool arm(bool in1_extends, uint32_t max_ms, bool retracted, bool deployed) {
        if (moving_ || max_ms < 50 || max_ms > 2500 || (retracted && deployed))
            return false;
        in1_extends_ = in1_extends;
        limit_us_ = uint64_t(max_ms) * 1000;
        armed_ = true;
        consumed_ = false;
        reason_ = Stop::None;
        return true;
    }

    bool start(CameraDrive direction, uint64_t now, bool retracted, bool deployed) {
        if (!armed_ || consumed_ || moving_ || fault() ||
            (direction != CameraDrive::Extend && direction != CameraDrive::Retract) ||
            (retracted && deployed) ||
            (direction == CameraDrive::Extend ? deployed : retracted))
            return false;
        consumed_ = moving_ = true;
        direction_ = direction;
        start_us_ = serviced_us_ = observed_us_ = now;
        return true;
    }

    // A true result means the pins must be driven low immediately. Poll the
    // elapsed time BEFORE accepting a service heartbeat, even after a UI stall.
    bool poll(uint64_t now, bool retracted, bool deployed, bool serviced) {
        if (!moving_)
            return false;
        if (now < observed_us_) halt(Stop::Clock);
        else if (retracted && deployed) halt(Stop::ConflictingLimits);
        else if (now - start_us_ >= limit_us_) halt(Stop::Timeout);
        else if (now - serviced_us_ >= 100000) halt(Stop::StaleService);
        else if (direction_ == CameraDrive::Extend ? deployed : retracted) halt(Stop::Target);
        else {
            observed_us_ = now;
            if (serviced) serviced_us_ = now;
        }
        return !moving_;
    }

    void stop() { if (moving_) halt(Stop::Manual); }
    void disarm() { stop(); armed_ = false; }
    bool armed() const { return armed_; }
    bool moving() const { return moving_; }
    bool consumed() const { return consumed_; }
    Stop reason() const { return reason_; }
    bool fault() const { return reason_ == Stop::Timeout || reason_ == Stop::StaleService ||
                                reason_ == Stop::ConflictingLimits || reason_ == Stop::Clock; }
    // A started and armed operation drives only one input, never both.
    bool drive_in1() const {
        return moving_ && ((direction_ == CameraDrive::Extend) == in1_extends_);
    }
    bool drive_in2() const { return moving_ && !drive_in1(); }

  private:
    void halt(Stop reason) { reason_ = reason; moving_ = false; direction_ = CameraDrive::Stop; }
    CameraDrive direction_ = CameraDrive::Stop;
    Stop reason_ = Stop::None;
    uint64_t limit_us_ = 0, start_us_ = 0, serviced_us_ = 0, observed_us_ = 0;
    bool in1_extends_ = false, armed_ = false, consumed_ = false, moving_ = false;
};
} // namespace pc
