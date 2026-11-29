#pragma once
#include <array>
#include <cstdint>
#include <string>
namespace pc {
enum class KeyType { Press, Release, Long, Repeat };
struct KeyEvent {
    int key = 0;
    KeyType type = KeyType::Press;
    uint64_t time_ms = 0;
    bool shift = false, alpha = false;
};
class Keyboard {
    struct State {
        bool raw = false, stable = false, long_sent = false;
        uint64_t changed = 0, pressed = 0, next_repeat = 0;
    };
    std::array<State, 49> keys_{};
    std::array<KeyEvent, 128> events_{};
    unsigned head_ = 0, tail_ = 0;
    uint64_t last_ = 0;
    bool overflow_ = false;
    void emit(int, KeyType, uint64_t);

  public:
    static constexpr uint64_t debounce_ms = 20, long_ms = 700, repeat_delay_ms = 500,
                              repeat_ms = 80;
    bool update(const std::array<bool, 49> &, uint64_t time_ms);
    bool pop(KeyEvent &);
    void reset(uint64_t time_ms);
    bool down(int i) const { return i >= 0 && i < 49 && keys_[i].stable; }
    bool overflowed() const { return overflow_; }
};
struct KeyDefinition {
    std::string action, shifted, alpha;
};
const std::array<KeyDefinition, 49> &default_keymap();
} // namespace pc
