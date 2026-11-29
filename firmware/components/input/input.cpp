#include "pc/input.hpp"
namespace pc {
void Keyboard::emit(int k, KeyType type, uint64_t now) {
    unsigned next = (head_ + 1) % events_.size();
    if (next == tail_) {
        overflow_ = true;
        return;
    }
    events_[head_] = {k, type, now, keys_[0].stable, keys_[1].stable};
    head_ = next;
}
bool Keyboard::pop(KeyEvent &e) {
    if (tail_ == head_)
        return false;
    e = events_[tail_];
    tail_ = (tail_ + 1) % events_.size();
    return true;
}
void Keyboard::reset(uint64_t now) {
    head_=tail_=0;overflow_=false;last_=now;
    for(int i=0;i<49;++i) {
        bool pressed=keys_[i].stable;keys_[i]={};
        if(pressed)emit(i,KeyType::Release,now);
    }
}
bool Keyboard::update(const std::array<bool, 49> &raw, uint64_t now) {
    if (now < last_)
        return false;
    last_ = now;
    for (int i = 0; i < 49; ++i) {
        auto &s = keys_[i];
        if (raw[i] != s.raw) {
            s.raw = raw[i];
            s.changed = now;
        }
        if (s.stable != s.raw && now - s.changed >= debounce_ms) {
            s.stable = s.raw;
            if (s.stable) {
                s.pressed = now;
                s.long_sent = false;
                s.next_repeat = now + repeat_delay_ms;
                emit(i, KeyType::Press, now);
            } else
                emit(i, KeyType::Release, now);
        }
        if (s.stable) {
            if (!s.long_sent && now - s.pressed >= long_ms) {
                s.long_sent = true;
                emit(i, KeyType::Long, now);
            }
            if (now >= s.next_repeat) {
                emit(i, KeyType::Repeat, now);
                s.next_repeat = now + repeat_ms;
            }
        }
    }
    return true;
}
const std::array<KeyDefinition, 49> &default_keymap() {
    // SW identities are physical; this pop!calc function layer is independently authored.
    static const std::array<KeyDefinition, 49> k{{
#define PC_KEY(primary,shift,alpha) {primary,shift,alpha},
#include "pc/keymap.inc"
#undef PC_KEY
    }};
    return k;
}
} // namespace pc
