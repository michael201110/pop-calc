#include "pc/power.hpp"
namespace pc {
Status PowerManager::transition(PowerState next) {
    if (state_ == PowerState::Shutdown)
        return Status::Blocked;
    if (!simulation_ && next != PowerState::Active)
        return Status::Blocked;
    state_ = next;
    return Status::Ok;
}
} // namespace pc
