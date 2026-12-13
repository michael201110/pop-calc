#pragma once
#include <cstdint>

namespace pc::w25q512 {
constexpr uint32_t im = 0xEF7020;
constexpr uint32_t iq = 0xEF4020;
constexpr bool matches(uint32_t jedec, uint32_t bytes) {
    return (jedec == im || jedec == iq) && bytes == 64u * 1024u * 1024u;
}
// Only accept the expected factory QE state. IQ uses fixed QE even in standard SPI.
constexpr bool factory_qe(uint32_t jedec, uint8_t sr2) {
    return (jedec == im && !(sr2 & 2)) || (jedec == iq && (sr2 & 2));
}
}
