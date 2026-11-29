#include "pc/camera.hpp"
namespace pc {
Status Camera::activate(CameraPosition position, bool restricted) const {
    if (restricted || position != CameraPosition::Deployed)
        return Status::Blocked;
    return Status::Unavailable; // no qualified sensor/clock/rails/init
}
} // namespace pc
