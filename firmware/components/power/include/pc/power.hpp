#pragma once
#include "pc/board.hpp"
namespace pc {
enum class PowerState { Active, DisplaySleep, Idle, Shutdown };
class PowerManager {
    PowerState state_ = PowerState::Active;
    bool simulation_ = false;

  public:
    explicit PowerManager(bool simulation = false) : simulation_(simulation) {}
    Status transition(PowerState);
    // Qualified UI standby is separate from terminal diagnostic shutdown.
    bool side_available(bool qualified) const { return simulation_ || qualified; }
    Status side_transition(PowerState next, bool qualified) {
        if (!side_available(qualified)) return Status::Blocked;
        state_=next;
        return Status::Ok;
    }
    PowerState state() const { return state_; }
    // U2 operates autonomously. CHG and PGOOD are not routed to the MCU.
    bool charge_control_available() const { return false; }
    bool physical_transition_verified() const { return false; }
    Status request_charge(bool) const { return Status::Blocked; }
};
} // namespace pc
