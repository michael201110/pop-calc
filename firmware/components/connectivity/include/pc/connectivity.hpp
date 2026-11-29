#pragma once
#include "pc/board.hpp"
#include <string_view>
namespace pc {
enum class MessageClass { Radio, SystemControl, Compute };
class Connectivity {
  public:
    Status send(MessageClass, std::string_view, bool restricted) const;
    bool connected() const { return false; }
    Status shutdown() const { return Status::Unavailable; } // no claim of independent C6 RF kill
};
} // namespace pc
