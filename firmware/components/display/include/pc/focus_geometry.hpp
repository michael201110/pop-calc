#pragma once

#include <cstddef>
#include <cstdint>

namespace pc::focus {
inline constexpr int portrait_width = 480;
inline constexpr int portrait_height = 854;
inline constexpr int landscape_width = portrait_height;
inline constexpr int landscape_height = portrait_width;
inline constexpr std::size_t scan_bytes = std::size_t(portrait_width) * portrait_height * 3;

// ESP-IDF RGB888 DMA stores the least-significant byte of each pixel first.
// An entire target buffer is filled before it is submitted for scan-out.
inline void rotate_rgb565_to_scanout(const uint16_t *source, uint8_t *target, bool clockwise) {
    constexpr int tile = 16;
    for (int left = 0; left < landscape_width; left += tile) {
        const int right = left + tile < landscape_width ? left + tile : landscape_width;
        for (int y = 0; y < landscape_height; ++y) {
            for (int x = left; x < right; ++x) {
                const auto value = source[y * landscape_width + x];
                const auto red = (value >> 11) & 0x1f;
                const auto green = (value >> 5) & 0x3f;
                const auto blue = value & 0x1f;
                const int u = clockwise ? portrait_width - 1 - y : y;
                const int v = clockwise ? x : portrait_height - 1 - x;
                auto *pixel = target + 3 * (v * portrait_width + u);
                pixel[0] = uint8_t((blue << 3) | (blue >> 2));
                pixel[1] = uint8_t((green << 2) | (green >> 4));
                pixel[2] = uint8_t((red << 3) | (red >> 2));
            }
        }
    }
}
} // namespace pc::focus
