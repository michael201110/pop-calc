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
    PowerState state() const { return state_; }
    bool charging_enabled() const { return false; }
    bool physical_transition_verified() const { return false; }
    Status request_charge(bool) const { return Status::Blocked; }
};
} // namespace pc
