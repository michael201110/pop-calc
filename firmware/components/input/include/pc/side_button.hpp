#pragma once
#include <cstdint>

namespace pc {
// Active-low side-button input. A held button at startup must be released
// before it can generate a request. This does not configure or wake hardware.
class SideButton {
    bool raw_high_, stable_high_, armed_;
    uint64_t changed_, last_;
public:
    static constexpr uint64_t debounce_ms = 20;
    explicit SideButton(bool initial_high, uint64_t now = 0)
        : raw_high_(initial_high), stable_high_(initial_high),
          armed_(initial_high), changed_(now), last_(now) {}

    // Returns true exactly once for a debounced press. Reject stale samples.
    bool update(bool high, uint64_t now) {
        if (now < last_) return false;
        last_ = now;
        if (high != raw_high_) { raw_high_ = high; changed_ = now; }
        if (raw_high_ == stable_high_ || now - changed_ < debounce_ms) return false;
        stable_high_ = raw_high_;
        if (stable_high_) { armed_ = true; return false; }
        if (!armed_) return false;
        armed_ = false;
        return true;
    }
};
} // namespace pc
