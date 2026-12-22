#pragma once
#include "pc/board.hpp"
namespace pc {
enum class CameraPosition { Unknown, Retracted, Deployed };
class Camera {
  public:
    Status activate(CameraPosition, bool restricted) const;
    Status deactivate() const { return Status::Blocked; }
};
} // namespace pc
