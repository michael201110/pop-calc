#include "pc/connectivity.hpp"
namespace pc {
Status Connectivity::send(MessageClass type, std::string_view payload, bool restricted) const {
    if (payload.size() > 256)
        return Status::Invalid;
    if (restricted || type == MessageClass::Compute)
        return Status::Blocked;
    return Status::Unavailable; // no hosted transport/server handshake yet
}
} // namespace pc
