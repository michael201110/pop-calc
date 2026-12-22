#pragma once
#include "pc/board.hpp"
#include <cstddef>
#include <cstdint>
#include <memory>
#include <string_view>
namespace pc {
class Framebuffer {
    int width_ = 0, height_ = 0;
    std::unique_ptr<uint16_t[]> pixels_;
    int logical_width_ = 0, logical_height_ = 0;
    int clip_x_=0,clip_y_=0,clip_w_=4096,clip_h_=4096;

  public:
    bool allocate(int w, int h, std::size_t budget = 1536000);
    int width() const { return width_; }
    int height() const { return height_; }
    const uint16_t *data() const { return pixels_.get(); }
    bool ready() const { return bool(pixels_); }
    void clear(uint16_t);
    // Full-frame fades and a packed 4-bit alpha mask. Both are in-place.
    void scale_to_black(unsigned level);
    void blend_mask4(const uint8_t *, int sw, int sh, int x, int y, int w, int h,
                     uint16_t color, unsigned opacity);
    void clip(int x,int y,int w,int h) {clip_x_=x;clip_y_=y;clip_w_=w;clip_h_=h;}
    void reset_clip() {clip_x_=clip_y_=0;clip_w_=clip_h_=4096;}
    void pixel(int, int, uint16_t);
    uint16_t at(int, int) const;
    // Move already-drawn pixels within a logical band. No second framebuffer is needed.
    void slide_band(int top, int bottom, int dx, int dy, uint16_t background);
    void rect(int, int, int, int, uint16_t);
    // One logical row of an RGB565 gradient; dither at native pixel resolution.
    void gradient_row(int x, int y, int w, uint16_t top, uint16_t bottom, int step, int steps);
    // Bounded software previews: source at most320x240, no temporary framebuffer.
    // Nearest-cell scaling follows rect()'s logical/physical clipping exactly.
    bool blit_rgb565(const uint16_t *source, std::size_t count, int source_width,
                     int source_height, int x, int y, int width, int height);
    void line(int, int, int, int, uint16_t);
    void text(int, int, std::string_view, uint16_t, int scale = 2, bool wrap = true);
    void logical_size(int w, int h) {
        if (w > 0 && h > 0) {
            logical_width_ = w;
            logical_height_ = h;
        }
    }
    int logical_width() const { return logical_width_ ? logical_width_ : width_; }
    int logical_height() const { return logical_height_ ? logical_height_ : height_; }
};
class Display {
  public:
    virtual ~Display() = default;
    virtual Status present(const Framebuffer &, int x = 0, int y = 0, int w = 800, int h = 480) = 0;
    virtual Status sleep(bool) = 0;
    virtual Status brightness(unsigned percent) = 0;
};
// Hardware integration deliberately has no fabricated ST7701S command table.
class UnqualifiedPanel final : public Display {
  public:
    Status present(const Framebuffer &, int, int, int, int) override { return Status::Blocked; }
    Status sleep(bool) override { return Status::Blocked; }
    Status brightness(unsigned percent) override {
        return percent > 100 ? Status::Invalid : Status::Blocked;
    }
};
} // namespace pc
