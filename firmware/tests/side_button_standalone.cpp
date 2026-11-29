#include "pc/side_button.hpp"
#include <cstdlib>
#include <iostream>
#define assert(condition) do { if (!(condition)) { \
    std::cerr << "Side-button check failed at line " << __LINE__ << '\n'; \
    std::exit(1); \
} } while (false)
int main() {
    pc::SideButton b(true);
    assert(!b.update(false, 1));
    assert(!b.update(true, 10)); // bounce cancels the press
    assert(!b.update(false, 12));
    assert(!b.update(false, 31));
    assert(b.update(false, 32));
    assert(!b.update(false, 1000)); // held key never repeats
    assert(!b.update(true, 1001));
    assert(!b.update(true, 1021));
    assert(!b.update(false, 1022));
    assert(b.update(false, 1042));
    assert(!b.update(true, 100)); // stale sample ignored
    pc::SideButton held(false);
    assert(!held.update(false, 30));
    assert(!held.update(true, 31));
    assert(!held.update(true, 51));
    assert(!held.update(false, 52));
    assert(held.update(false, 72));
}
