#include "pc/display.hpp"
#include "pc/font_atlas.hpp"
#include <algorithm>
#include <array>
#include <cctype>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>
namespace pc {
bool Framebuffer::allocate(int w, int h, std::size_t budget) {
    if (w <= 0 || h <= 0 || w > 4096 || h > 4096)
        return false;
    auto count = static_cast<std::size_t>(w) * static_cast<std::size_t>(h);
    if (count > budget / sizeof(uint16_t))
        return false;
    auto next = std::unique_ptr<uint16_t[]>(new (std::nothrow) uint16_t[count]);
    if (!next)
        return false;
    pixels_ = std::move(next);
    width_ = w;
    height_ = h;
    logical_width_ = w;
    logical_height_ = h;
    clear(0);
    return true;
}
void Framebuffer::clear(uint16_t c) {
    if(clip_x_ || clip_y_ || clip_w_<logical_width() || clip_h_<logical_height()) {
        rect(clip_x_,clip_y_,clip_w_,clip_h_,c);return;
    }
    if (pixels_)
        std::fill_n(pixels_.get(), std::size_t(width_) * height_, c);
}
void Framebuffer::scale_to_black(unsigned level) {
    if (!pixels_ || level>=255) return;
    if (level==0) { clear(0);return; }
    uint8_t by5[32],by6[64];
    for (unsigned i=0;i<32;++i) by5[i]=uint8_t((i*level+127)/255);
    for (unsigned i=0;i<64;++i) by6[i]=uint8_t((i*level+127)/255);
    const auto count=std::size_t(width_)*height_;
    for (std::size_t i=0;i<count;++i) {
        const unsigned p=pixels_[i];
        pixels_[i]=uint16_t(by5[p>>11]<<11 | by6[p>>5&63]<<5 | by5[p&31]);
    }
}
void Framebuffer::blend_mask4(const uint8_t *mask,int sw,int sh,int x,int y,int w,int h,
                              uint16_t color,unsigned opacity) {
    if (!pixels_ || !mask || sw<=0 || sh<=0 || w<=0 || h<=0 || !opacity) return;
    opacity=std::min(opacity,255u);
    const auto scale=[](int v,int dim,int logical){return int(int64_t(v)*dim/logical);};
    const int left=scale(x,width_,logical_width()),top=scale(y,height_,logical_height());
    const int right=scale(x+w,width_,logical_width()),bottom=scale(y+h,height_,logical_height());
    const int cw=right-left,ch=bottom-top;
    if (cw<=0 || ch<=0) return;
    const unsigned r=color>>11,g=color>>5&63,b=color&31;
    const int min_x=std::max(0,left),max_x=std::min(width_,right);
    const int min_y=std::max(0,top),max_y=std::min(height_,bottom);
    for (int yy=min_y;yy<max_y;++yy) {
        const int offset=(yy-top)*sh/ch*sw;
        auto *row=pixels_.get()+std::size_t(yy)*width_;
        for (int xx=min_x;xx<max_x;++xx) {
            const int index=offset+(xx-left)*sw/cw;
            const unsigned packed=mask[index/2];
            const unsigned nibble=(index&1)?packed&15:packed>>4;
            if (!nibble) continue;
            const unsigned a=(nibble*opacity+7)/15,i=255-a,prev=row[xx];
            row[xx]=uint16_t(((r*a+(prev>>11)*i+127)/255)<<11 |
                             ((g*a+(prev>>5&63)*i+127)/255)<<5 |
                             (b*a+(prev&31)*i+127)/255);
        }
    }
}
void Framebuffer::pixel(int x, int y, uint16_t c) {
    if(x<clip_x_ || y<clip_y_ || x>=clip_x_+clip_w_ || y>=clip_y_+clip_h_)return;
    if (pixels_ && logical_width() == width_ && logical_height() == height_) {
        if (x >= 0 && y >= 0 && x < width_ && y < height_)
            pixels_[std::size_t(y) * width_ + x] = c;
        return;
    }
    if (pixels_ && x >= 0 && y >= 0 && x < logical_width() && y < logical_height()) {
        int x0 = int(int64_t(x) * width_ / logical_width()),
            x1 = int(int64_t(x + 1) * width_ / logical_width());
        int y0 = int(int64_t(y) * height_ / logical_height()),
            y1 = int(int64_t(y + 1) * height_ / logical_height());
        for (int yy = y0; yy < y1; ++yy)
            for (int xx = x0; xx < x1; ++xx)
                pixels_[std::size_t(yy) * width_ + xx] = c;
    }
}
void Framebuffer::gradient_row(int x, int y, int w, uint16_t top, uint16_t bottom,
                              int step, int steps) {
    if (!pixels_ || w <= 0 || y < clip_y_ || y >= clip_y_ + clip_h_ ||
        y < 0 || y >= logical_height()) return;
    if (steps <= 0 || step <= 0 || step >= steps || top == bottom) {
        rect(x,y,w,1,(steps > 0 && step >= steps) ? bottom : top);
        return;
    }
    const int left = std::max({0, x, clip_x_});
    const int right = std::min({logical_width(), x+w, clip_x_+clip_w_});
    if (left >= right) return;
    const int x0 = int(int64_t(left)*width_/logical_width());
    const int x1 = int(int64_t(right)*width_/logical_width());
    const int y0 = int(int64_t(y)*height_/logical_height());
    const int y1 = int(int64_t(y+1)*height_/logical_height());
    // Interpolate at 1/16th-channel precision, then distribute the remainder
    // with phase-shifted Bayer rows so flat gradients don't form visible bands.
    auto mix = [&](int shift, int mask) {
        const int a = (top >> shift) & mask, b = (bottom >> shift) & mask;
        return ((a*(steps-step) + b*step)*16 + steps/2)/steps;
    };
    const int r=mix(11,31), g=mix(5,63), b=mix(0,31);
    constexpr uint8_t bayer[4][4] = {{0,8,2,10},{12,4,14,6},{3,11,1,9},{15,7,13,5}};
    for (int yy=y0; yy<y1; ++yy) {
        uint16_t colors[4];
        for (int i=0; i<4; ++i) {
            const auto &row=bayer[yy&3];
            colors[i]=uint16_t(((r+row[i])>>4)<<11 | ((g+row[(i+2)&3])>>4)<<5 |
                               ((b+row[(i+1)&3])>>4));
        }
        auto *line=pixels_.get()+std::size_t(yy)*width_;
        for (int xx=x0; xx<x1; ++xx) line[xx]=colors[xx&3];
    }
}
uint16_t Framebuffer::at(int x, int y) const {
    return pixels_ && x >= 0 && y >= 0 && x < width_ && y < height_
               ? pixels_[std::size_t(y) * width_ + x]
               : 0;
}
void Framebuffer::slide_band(int top,int bottom,int dx,int dy,uint16_t background) {
    if(!pixels_ || logical_width()<=0 || logical_height()<=0) return;
    const auto sy=[&](int y){return int(int64_t(y)*height_/logical_height());};
    const int y0=sy(std::clamp(top,0,logical_height()));
    const int y1=sy(std::clamp(bottom,0,logical_height()));
    if(y1<=y0) return;
    const int span=y1-y0;
    const auto area=std::size_t(width_)*span;
    auto *dst=pixels_.get()+std::size_t(y0)*width_;
    const int vy=int(std::clamp(int64_t(dy)*height_/logical_height(),-int64_t(span),int64_t(span)));
    const int vx=int(std::clamp(int64_t(dx)*width_/logical_width(),-int64_t(width_),int64_t(width_)));
    if(vy!=0) {
        const auto gap=std::size_t(vy>0?vy:-vy)*width_;
        if(vy>0) {
            std::memmove(dst+gap,dst,(area-gap)*sizeof(uint16_t));
            std::fill_n(dst,gap,background);
        } else {
            std::memmove(dst,dst+gap,(area-gap)*sizeof(uint16_t));
            std::fill_n(dst+area-gap,gap,background);
        }
    }
    if(vx!=0) {
        const int gap=vx>0?vx:-vx;
        for(int y=0;y<span;++y) {
            auto *row=dst+std::size_t(y)*width_;
            if(vx>0) {
                std::memmove(row+gap,row,std::size_t(width_-gap)*sizeof(uint16_t));
                std::fill_n(row,gap,background);
            } else {
                std::memmove(row,row+gap,std::size_t(width_-gap)*sizeof(uint16_t));
                std::fill_n(row+width_-gap,gap,background);
            }
        }
    }
}
void Framebuffer::rect(int x,int y,int w,int h,uint16_t color) {
    if(!pixels_||w<=0||h<=0)return;
    // A union of scaled logical pixels is exactly one contiguous physical span.
    // Clip once, then fill rows instead of rechecking/scaling every pixel.
    int64_t left=std::max<int64_t>({0,x,clip_x_}),top=std::max<int64_t>({0,y,clip_y_});
    int64_t right=std::min<int64_t>({logical_width(),int64_t(x)+w,int64_t(clip_x_)+clip_w_});
    int64_t bottom=std::min<int64_t>({logical_height(),int64_t(y)+h,int64_t(clip_y_)+clip_h_});
    if(right<=left||bottom<=top)return;
    int x0=int(left*width_/logical_width()),x1=int(right*width_/logical_width());
    int y0=int(top*height_/logical_height()),y1=int(bottom*height_/logical_height());
    for(int row=y0;row<y1;++row)std::fill_n(pixels_.get()+std::size_t(row)*width_+x0,x1-x0,color);
}
bool Framebuffer::blit_rgb565(const uint16_t *source, std::size_t count, int sw, int sh,
                             int x, int y, int w, int h) {
    if (!pixels_ || !source || sw<=0 || sh<=0 || sw>320 || sh>240 || w<=0 || h<=0 ||
        count<std::size_t(sw)*std::size_t(sh)) return false;
    const int lw=logical_width(),lh=logical_height();
    const int64_t left=std::max<int64_t>({0,x,clip_x_});
    const int64_t top=std::max<int64_t>({0,y,clip_y_});
    const int64_t right=std::min<int64_t>({lw,int64_t(x)+w,int64_t(clip_x_)+clip_w_});
    const int64_t bottom=std::min<int64_t>({lh,int64_t(y)+h,int64_t(clip_y_)+clip_h_});
    if (right<=left || bottom<=top) return true;
    // Calculate shared source-cell boundaries once. Mapping the same clipped
    // logical boundaries as rect() preserves exact pixels at every resolution,
    // including collapsed cells during downscaling. Stack storage:1284 bytes.
    std::array<int,321> edges{};
    for (int column=0;column<=sw;++column) {
        const auto logical=std::clamp(int64_t(x)+int64_t(column)*w/sw,left,right);
        edges[column]=int(logical*width_/lw);
    }
    int y0=int(top*height_/lh);
    for (int row=0;row<sh;++row) {
        const auto logical=std::clamp(int64_t(y)+int64_t(row+1)*h/sh,top,bottom);
        const int y1=int(logical*height_/lh);
        for (int yy=y0;yy<y1;++yy) {
            auto *destination=pixels_.get()+std::size_t(yy)*width_;
            for (int column=0;column<sw;++column)
                std::fill_n(destination+edges[column],edges[column+1]-edges[column],
                            source[std::size_t(row)*sw+column]);
        }
        y0=y1;
    }
    return true;
}
void Framebuffer::line(int x, int y, int xx, int yy, uint16_t c) {
    if (!pixels_ || (x < 0 && xx < 0) || (y < 0 && yy < 0) ||
        (x >= logical_width() && xx >= logical_width()) ||
        (y >= logical_height() && yy >= logical_height()))
        return;
    // Endpoint clipping bounds work; graph sampling itself only supplies in-view endpoints.
    x = std::clamp(x, 0, logical_width() - 1);
    xx = std::clamp(xx, 0, logical_width() - 1);
    y = std::clamp(y, 0, logical_height() - 1);
    yy = std::clamp(yy, 0, logical_height() - 1);
    int dx = std::abs(xx - x), sx = x < xx ? 1 : -1, dy = -std::abs(yy - y), sy = y < yy ? 1 : -1,
        err = dx + dy;
    for (;;) {
        pixel(x, y, c);
        if (x == xx && y == yy)
            break;
        int e = 2 * err;
        if (e >= dy) {
            err += dy;
            x += sx;
        }
        if (e <= dx) {
            err += dx;
            y += sy;
        }
    }
}
namespace {
// Compact original bitmap alphabet, five columns per glyph, seven rows.
const uint8_t *glyph(char c) {
    static const uint8_t letters[26][5] = {
        {126, 9, 9, 9, 126},   {127, 73, 73, 73, 54}, {62, 65, 65, 65, 34},  {127, 65, 65, 34, 28},
        {127, 73, 73, 73, 65}, {127, 9, 9, 9, 1},     {62, 65, 73, 73, 122}, {127, 8, 8, 8, 127},
        {65, 65, 127, 65, 65}, {32, 64, 65, 63, 1},   {127, 8, 20, 34, 65},  {127, 64, 64, 64, 64},
        {127, 2, 12, 2, 127},  {127, 2, 4, 8, 127},   {62, 65, 65, 65, 62},  {127, 9, 9, 9, 6},
        {62, 65, 81, 33, 94},  {127, 9, 25, 41, 70},  {38, 73, 73, 73, 50},  {1, 1, 127, 1, 1},
        {63, 64, 64, 64, 63},  {31, 32, 64, 32, 31},  {63, 64, 56, 64, 63},  {99, 20, 8, 20, 99},
        {3, 4, 120, 4, 3},     {97, 81, 73, 69, 67}};
    static const uint8_t digits[10][5] = {
        {62, 81, 73, 69, 62},  {0, 66, 127, 64, 0},  {98, 81, 73, 73, 70}, {34, 65, 73, 73, 54},
        {24, 20, 18, 127, 16}, {39, 69, 69, 69, 57}, {62, 73, 73, 73, 50}, {1, 113, 9, 5, 3},
        {54, 73, 73, 73, 54},  {38, 73, 73, 73, 62}};
    static const uint8_t blank[5] = {0, 0, 0, 0, 0};
    c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
    if (c >= 'A' && c <= 'Z')
        return letters[c - 'A'];
    if (c >= '0' && c <= '9')
        return digits[c - '0'];
    static const uint8_t plus[5] = {8, 8, 62, 8, 8}, minus[5] = {8, 8, 8, 8, 8},
                         eq[5] = {20, 20, 20, 20, 20}, dot[5] = {0, 96, 96, 0, 0},
                         colon[5] = {0, 54, 54, 0, 0}, slash[5] = {64, 32, 16, 8, 4},
                         lp[5] = {0, 28, 34, 65, 0}, rp[5] = {0, 65, 34, 28, 0},
                         star[5] = {20, 8, 62, 8, 20}, hat[5] = {4, 2, 1, 2, 4},
                         question[5] = {2, 1, 81, 9, 6};
    static const uint8_t comma[5] = {0, 64, 32, 0, 0}, bang[5] = {0, 0, 95, 0, 0},
                         percent[5] = {99, 19, 8, 100, 99}, underscore[5] = {64, 64, 64, 64, 64},
                         lb[5] = {0, 127, 65, 65, 0}, rb[5] = {0, 65, 65, 127, 0};
    switch (c) {
    case '+':
        return plus;
    case '-':
        return minus;
    case '=':
        return eq;
    case '.':
        return dot;
    case ':':
        return colon;
    case '/':
        return slash;
    case '(':
        return lp;
    case ')':
        return rp;
    case '*':
        return star;
    case '^':
        return hat;
    case '?':
        return question;
    case ',':
        return comma;
    case '!':
        return bang;
    case '%':
        return percent;
    case '_':
        return underscore;
    case '[':
        return lb;
    case ']':
        return rb;
    default:
        return blank;
    }
}
} // namespace
void Framebuffer::text(int x, int y, std::string_view s, uint16_t color, int scale, bool wrap) {
    if (scale < 1 || scale > 8 || !pixels_)
        return;
    int start = x;
    auto blend565 = [](uint16_t bg, uint16_t fg, int num, int den) {
        int r = (((bg >> 11) & 31) * (den - num) + ((fg >> 11) & 31) * num) / den;
        int g = (((bg >> 5) & 63) * (den - num) + ((fg >> 5) & 63) * num) / den;
        int b = ((bg & 31) * (den - num) + (fg & 31) * num) / den;
        return uint16_t((r << 11) | (g << 5) | b);
    };
    // Anti-aliased atlas glyphs (DejaVu Sans Mono, scales 1-3): 4-bit coverage
    // per pixel, blended against the current background. Same 6*scale advance
    // and 9*scale pitch as the bitmap font, so all layout metrics are unchanged.
    auto draw_atlas = [&](int glyph_id, int gx, int gy) {
        const int gw = 6 * scale, gh = 9 * scale;
        const uint8_t *cell = font_atlas::data_for_scale(scale) +
                              std::size_t(glyph_id) * std::size_t(gw * gh / 2);
        for (int dy = 0; dy < gh; ++dy) {
            const int ly = gy + dy;
            if (ly < clip_y_ || ly >= clip_y_ + clip_h_)
                continue;
            for (int dx = 0; dx < gw; ++dx) {
                const int lx = gx + dx;
                if (lx < clip_x_ || lx >= clip_x_ + clip_w_)
                    continue;
                const int idx = dy * gw + dx;
                const uint8_t byte = cell[idx / 2];
                const int cov = (idx % 2 == 0) ? byte >> 4 : byte & 15;
                if (!cov)
                    continue;
                if (cov == 15) {
                    pixel(lx, ly, color);
                    continue;
                }
                int px = int(int64_t(std::max(lx, 0)) * width_ / logical_width());
                int py = int(int64_t(std::max(ly, 0)) * height_ / logical_height());
                px = std::clamp(px, 0, width_ - 1);
                py = std::clamp(py, 0, height_ - 1);
                pixel(lx, ly, blend565(pixels_[std::size_t(py) * width_ + px], color, cov, 15));
            }
        }
    };
    for (std::size_t i = 0; i < s.size(); ++i) {
        unsigned char c = s[i];
        if (c == '\n') {
            x = start;
            y += 9 * scale;
            continue;
        }
        if (c == 0xcf && i + 1 < s.size() && static_cast<unsigned char>(s[i + 1]) == 0x80) {
            if (scale <= 3) {
                draw_atlas(95, x, y);
            } else {
                line(x, y + scale, x + 4 * scale, y + scale, color);
                rect(x + scale, y + scale, scale, 6 * scale, color);
                rect(x + 3 * scale, y + scale, scale, 6 * scale, color);
            }
            ++i;
        } else if (c == 0xe2 && i + 2 < s.size() && static_cast<unsigned char>(s[i + 1]) == 0x88 &&
                   static_cast<unsigned char>(s[i + 2]) == 0x9a) {
            if (scale <= 3) {
                draw_atlas(96, x, y);
            } else {
                line(x, y + 4 * scale, x + scale, y + 6 * scale, color);
                line(x + scale, y + 6 * scale, x + 2 * scale, y, color);
                line(x + 2 * scale, y, x + 5 * scale, y, color);
            }
            i += 2;
        } else if (scale <= 3) {
            // Preserve the atlas' mixed-case glyphs (CG100-style UI labels);
            // only the legacy supersampled scale>3 bitmap font is uppercase-only.
            if (c >= 32 && c <= 126)
                draw_atlas(c - 32, x, y);
        } else {
            // Coverage-anti-aliased glyphs: supersample each destination pixel
            // 3x3 against the 5x7 bitmap and blend RGB565 edges instead of
            // stamping hard-edged blocks (removes the pixelated look at
            // scale 2-3; identical output at scale 1).
            constexpr int SS = 3;
            auto bits = glyph(static_cast<char>(c));
            auto blend = [](uint16_t bg, uint16_t fg, int num) {
                const int den = SS * SS;
                int r = (((bg >> 11) & 31) * (den - num) + ((fg >> 11) & 31) * num) / den;
                int g = (((bg >> 5) & 63) * (den - num) + ((fg >> 5) & 63) * num) / den;
                int b = ((bg & 31) * (den - num) + (fg & 31) * num) / den;
                return uint16_t((r << 11) | (g << 5) | b);
            };
            for (int dy = 0; dy < 7 * scale; ++dy) {
                const int ly = y + dy;
                if (ly < clip_y_ || ly >= clip_y_ + clip_h_)
                    continue;
                for (int dx = 0; dx < 5 * scale; ++dx) {
                    const int lx = x + dx;
                    if (lx < clip_x_ || lx >= clip_x_ + clip_w_)
                        continue;
                    int cov = 0;
                    for (int sy = 0; sy < SS; ++sy) {
                        const int brow = (dy * SS + sy) / (scale * SS);
                        if (brow > 6)
                            continue;
                        for (int sx = 0; sx < SS; ++sx) {
                            const int bcol = (dx * SS + sx) / (scale * SS);
                            if (bcol <= 4 && (bits[bcol] & (1 << brow)))
                                ++cov;
                        }
                    }
                    if (!cov)
                        continue;
                    if (cov == SS * SS) {
                        pixel(lx, ly, color);
                        continue;
                    }
                    int px = int(int64_t(std::max(lx, 0)) * width_ / logical_width());
                    int py = int(int64_t(std::max(ly, 0)) * height_ / logical_height());
                    px = std::clamp(px, 0, width_ - 1);
                    py = std::clamp(py, 0, height_ - 1);
                    pixel(lx, ly, blend(pixels_[std::size_t(py) * width_ + px], color, cov));
                }
            }
        }
        x += 6 * scale;
        if (x > logical_width() - 6 * scale) {
            if (!wrap)
                return;
            x = start;
            y += 9 * scale;
        }
        if (y >= logical_height())
            return;
    }
}
} // namespace pc
