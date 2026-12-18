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
// Gesture layer used by the power menu. Act on release for taps; a completed
// hold fires once and never falls through to a tap after the release.
enum class SideGesture { None, Tap, Hold };
class SidePowerButton {
    bool raw_, stable_, armed_, held_=false;
    uint64_t changed_, last_, down_=0;
public:
    static constexpr uint64_t hold_ms=650;
    explicit SidePowerButton(bool high, uint64_t now=0)
        : raw_(high), stable_(high), armed_(high), changed_(now), last_(now) {}
    SideGesture update(bool high, uint64_t now) {
        if (now<last_) return SideGesture::None;
        last_=now;
        if (high!=raw_) { raw_=high;changed_=now; }
        if (raw_!=stable_ && now-changed_>=SideButton::debounce_ms) {
            stable_=raw_;
            if (!stable_) { down_=changed_;held_=false; }
            else {
                const bool valid=armed_&&!held_;
                armed_=true;
                if (valid) return changed_-down_>=hold_ms?SideGesture::Hold:SideGesture::Tap;
            }
        }
        if (armed_ && !raw_ && !stable_ && !held_ && now-down_>=hold_ms) {
            held_=true;
            return SideGesture::Hold;
        }
        return SideGesture::None;
    }
};
} // namespace pc
