#pragma once
#include "pc/display.hpp"
#include "pc/expression.hpp"
namespace pc {
struct MathBox {
    int width = 0, ascent = 0, descent = 0;
};
class MathLayout {
    const Expression &expression_;
    mutable std::size_t selection_begin_=999,selection_end_=999;
    mutable bool caret_drawn_=false;
    mutable std::size_t caret_distance_=999;
    mutable int caret_x_=0,caret_y_=0,caret_scale_=2;
    MathBox measure_node(int, int) const;
    void draw_node(Framebuffer &, int, int, int, int, uint16_t, std::size_t) const;

  public:
    explicit MathLayout(const Expression &e) : expression_(e) {}
    MathBox measure(int scale = 2) const;
    void draw(Framebuffer &, int x, int baseline, int scale, uint16_t,
              std::size_t cursor = 999, std::size_t anchor = 999) const;
};
} // namespace pc
