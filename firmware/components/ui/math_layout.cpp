#include "pc/math_layout.hpp"
#include <algorithm>
namespace pc {
MathBox MathLayout::measure_node(int i, int s) const {
    if (i < 0)
        return {};
    const auto &n = expression_.nodes[i];
    if (n.kind == NodeKind::Number || n.kind == NodeKind::Name)
        return {(n.text=="pi" ? 1 : int(n.text.size())) * 6 * s, 7 * s, 2 * s};
    auto a = measure_node(n.a, s), b = measure_node(n.b, s);
    if (n.kind == NodeKind::Div)
        return {std::max(a.width, b.width) + 8 * s, a.ascent + a.descent + 4 * s,
                b.ascent + b.descent + 4 * s};
    if (n.kind == NodeKind::Pow) {
        b = measure_node(n.b, std::max(1, s - 1));
        return {a.width + b.width + 2 * s, a.ascent + b.ascent + b.descent, a.descent};
    }
    if (n.kind == NodeKind::Neg)
        return {a.width + 8 * s, a.ascent, a.descent};
    if (n.kind == NodeKind::Call) {
        if (n.text == "sqrt" || n.text == "root")
            return {a.width + 18 * s, a.ascent + 5 * s, a.descent};
        return {int(n.text.size() + 2) * 6 * s + a.width + (n.b >= 0 ? b.width + 6 * s : 0),
                std::max(a.ascent, b.ascent), std::max(a.descent, b.descent)};
    }
    return {a.width + b.width + (i == expression_.root ? 10 : 18) * s, std::max(a.ascent, b.ascent) + s,
            std::max(a.descent, b.descent) + s};
}
MathBox MathLayout::measure(int s) const {
    return measure_node(expression_.root, std::clamp(s, 1, 4));
}
void MathLayout::draw_node(Framebuffer &f, int i, int x, int y, int s, uint16_t color,
                           std::size_t cursor) const {
    if (i < 0)
        return;
    const auto &n = expression_.nodes[i];
    if(selection_begin_!=selection_end_ && n.begin>=selection_begin_ && n.end<=selection_end_) {
        auto box=measure_node(i,s);f.rect(x,y-box.ascent,box.width,box.ascent+box.descent,0xcebb);
    }
    auto a = measure_node(n.a, s), b = measure_node(n.b, s);
    if (n.kind == NodeKind::Number || n.kind == NodeKind::Name) {
        auto advance = [&](std::size_t pos) {
            const int distance = int(pos - n.begin);
            return distance * (n.text=="pi" ? 3 : 6) * s;
        };
        if(cursor!=999) {
            auto position=std::clamp(cursor,std::size_t(n.begin),std::size_t(n.end));
            auto distance=position>cursor?position-cursor:cursor-position;
            if(distance<caret_distance_) {caret_distance_=distance;caret_x_=x+advance(position);caret_y_=y;caret_scale_=s;}
        }
        auto left=std::max(std::size_t(n.begin),selection_begin_),right=std::min(std::size_t(n.end),selection_end_);
        if(right>left)f.rect(x+advance(left),y-7*s,advance(right)-advance(left),9*s,0xcebb);
        f.text(x, y - 7 * s, n.text == "pi" ? "π" : n.text, color, s, false);
        if (cursor >= n.begin && cursor <= n.end) {
            int cx = x + advance(cursor);
            f.rect(cx,y-8*s,2,10*s,0x21bd);caret_drawn_=true;
        }
        return;
    }
    if (n.kind == NodeKind::Div) {
        auto box = measure_node(i, s);
        int ay = y - 4 * s - a.descent, by = y + 4 * s + b.ascent;
        draw_node(f, n.a, x + (box.width - a.width) / 2, ay, s, color, cursor);
        f.line(x, y, x + box.width, y, color);
        draw_node(f, n.b, x + (box.width - b.width) / 2, by, s, color, cursor);
        return;
    }
    if (n.kind == NodeKind::Pow) {
        draw_node(f, n.a, x, y, s, color, cursor);
        draw_node(f, n.b, x + a.width + s, y - a.ascent, std::max(1, s - 1), color, cursor);
        return;
    }
    if (n.kind == NodeKind::Neg) {
        f.text(x, y - 7 * s, "-", color, s, false);
        draw_node(f, n.a, x + 8 * s, y, s, color, cursor);
        return;
    }
    if (n.kind == NodeKind::Call) {
        if (n.text == "sqrt" || n.text == "root") {
            int rx = x + 8 * s;
            f.line(rx, y - 3 * s, rx + 2 * s, y, color);
            f.line(rx + 2 * s, y, rx + 5 * s, y - a.ascent - 2 * s, color);
            f.line(rx + 5 * s, y - a.ascent - 2 * s, rx + a.width + 8 * s, y - a.ascent - 2 * s,
                   color);
            if (n.b >= 0)
                draw_node(f, n.b, x, y - a.ascent, 1, color, cursor);
            draw_node(f, n.a, x + 16 * s, y, s, color, cursor);
            return;
        }
        f.text(x, y - 7 * s, n.text + "(", color, s, false);
        int left = x + int(n.text.size() + 1) * 6 * s;
        draw_node(f, n.a, left, y, s, color, cursor);
        left += a.width;
        if (n.b >= 0) {
            f.text(left, y - 7 * s, ",", color, s, false);
            left += 6 * s;
            draw_node(f, n.b, left, y, s, color, cursor);
            left += b.width;
        }
        f.text(left, y - 7 * s, ")", color, s, false);
        return;
    }
    // Group nested operations only. The root already owns the whole expression.
    if (i == expression_.root) {
        draw_node(f,n.a,x,y,s,color,cursor);
        auto op = n.kind == NodeKind::Add ? "+" : n.kind == NodeKind::Sub ? "-" : "*";
        f.text(x+a.width+2*s,y-7*s,op,color,s,false);
        draw_node(f,n.b,x+a.width+10*s,y,s,color,cursor);
        return;
    }
    // Parenthesis strokes scale vertically to nested fractions.
    auto box = measure_node(i, s);
    int top = y - box.ascent, bottom = y + box.descent;
    f.line(x + 3 * s, top, x + s, top + 2 * s, color);
    f.line(x + s, top + 2 * s, x + s, bottom - 2 * s, color);
    f.line(x + s, bottom - 2 * s, x + 3 * s, bottom, color);
    draw_node(f, n.a, x + 4 * s, y, s, color, cursor);
    auto op = n.kind == NodeKind::Add ? "+" : n.kind == NodeKind::Sub ? "-" : "*";
    f.text(x + 4 * s + a.width, y - 7 * s, op, color, s, false);
    draw_node(f, n.b, x + 12 * s + a.width, y, s, color, cursor);
    int right = x + box.width;
    f.line(right - 3 * s, top, right - s, top + 2 * s, color);
    f.line(right - s, top + 2 * s, right - s, bottom - 2 * s, color);
    f.line(right - s, bottom - 2 * s, right - 3 * s, bottom, color);
}
void MathLayout::draw(Framebuffer &f, int x, int y, int s, uint16_t color,
                      std::size_t cursor, std::size_t anchor) const {
    if(anchor==999)anchor=cursor;
    selection_begin_=std::min(cursor,anchor);selection_end_=std::max(cursor,anchor);
    caret_drawn_=false;caret_distance_=999;
    draw_node(f, expression_.root, x, y, std::clamp(s, 1, 4), color, cursor);
    if(cursor!=999 && !caret_drawn_ && expression_.root>=0) {
        if(cursor>=expression_.source.size()) {caret_x_=x+measure(s).width+2;caret_y_=y;caret_scale_=s;}
        f.rect(caret_x_,caret_y_-8*caret_scale_,2,10*caret_scale_,0x21bd);
    }
}
} // namespace pc
