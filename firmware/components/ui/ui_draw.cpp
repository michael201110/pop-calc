#include "pc/ui_draw.hpp"
#include "pc/ui_assets.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>

namespace pc::ui {
std::string truncate(std::string_view s, int maxChars) {
    if (maxChars <= 0) return {};
    if (s.size() <= static_cast<std::size_t>(maxChars)) return std::string(s);
    if (maxChars <= 3) return std::string(maxChars, '.');
    return std::string(s.substr(0, static_cast<std::size_t>(maxChars - 3))) + "...";
}

namespace {
using namespace assets;
struct Typeface {
    const uint8_t *mask, *width;
    const uint16_t *offset;
    int height;
};
constexpr Typeface faces[] = {
    {font0, advance0, offset0, 16}, {font1, advance1, offset1, 20},
    {font2, advance2, offset2, 28}, {font3, advance3, offset3, 44}
};

int next_glyph(std::string_view &s) {
    unsigned char c = s.front();
    if (c < 128) {
        s.remove_prefix(1);
        return c >= 32 && c < 127 ? c - 32 : 0;
    }
    constexpr std::string_view special[] = {"\xcf\x80","\xe2\x88\x9a","\xe2\x88\x92","\xc3\x97","\xc3\xb7","\xe2\x80\xa6"};
    for (int i = 0; i < 6; ++i) {
        if (s.substr(0, special[i].size()) == special[i]) {
            s.remove_prefix(special[i].size());
            return 95 + i;
        }
    }
    do { s.remove_prefix(1); } while (!s.empty() && (s.front() & 192) == 128);
    return '?' - 32;
}

uint16_t blend(uint16_t a, uint16_t b, int t) {
    auto channel = [&](int shift, int mask) {
        return ((((a >> shift) & mask) * (15-t) + ((b >> shift) & mask) * t + 7) / 15) << shift;
    };
    return uint16_t(channel(11,31) | channel(5,63) | channel(0,31));
}

void shade(Framebuffer &f, int x, int y, uint16_t c, int opacity) {
    if (!opacity) return;
    if (opacity < 15) {
        int px = x * f.width() / f.logical_width(), py = y * f.height() / f.logical_height();
        c = blend(f.at(px, py), c, opacity);
    }
    f.pixel(x, y, c);
}

void mask(Framebuffer &f, int x, int y, const uint8_t *data, int width, int height, uint16_t color) {
    for (int j = 0; j < height; ++j)
        for (int i = 0; i < width; i += 2) {
            const auto byte = *data++;
            if (!byte) continue;
            shade(f, x+i, y+j, color, byte >> 4);
            shade(f, x+i+1, y+j, color, byte & 15);
        }
}
} // namespace

int measure(std::string_view s, Face face) {
    int width = 0;
    while (!s.empty()) width += faces[face].width[next_glyph(s)];
    return width;
}

void label(Framebuffer &f, int x, int y, std::string_view s, uint16_t color, Face face, int limit) {
    const auto &font = faces[face];
    const int end = x + limit;
    const bool shorten = measure(s, face) > limit;
    while (!s.empty()) {
        int g = next_glyph(s);
        if (shorten && x + font.width[g] + font.width[100] > end) {
            g = 100;
            s = {};
        }
        if (x + font.width[g] > end) break;
        const int width = (font.offset[g+1] - font.offset[g]) * 2 / font.height;
        mask(f, x, y, font.mask + font.offset[g], width, font.height, color);
        x += font.width[g];
    }
}

void text_clipped(Framebuffer &f, int x, int y, std::string_view s, int maxChars, uint16_t color, int scale) {
    const int width = std::min(kWidth-x, maxChars * 6 * scale);
    if (scale == 1 && measure(s, Caption) > width) {
        f.text(x, y, truncate(s, maxChars), color, 1, false);
        return;
    }
    label(f, x, y - (scale == 1 ? 3 : 1), s, color, scale == 1 ? Caption : scale == 2 ? Body : Heading, width);
}

void text_right(Framebuffer &f, int right, int y, std::string_view s, uint16_t color, int scale) {
    Face face = scale == 1 ? Caption : scale == 2 ? Body : Heading;
    label(f, std::max(0, right-measure(s,face)), y, s, color, face, right);
}

void rounded_rect(Framebuffer &f, int x, int y, int w, int h, int r, uint16_t fill,
                  bool border, uint16_t stroke) {
    if (w <= 0 || h <= 0) return;
    r = std::clamp(r, 0, std::min(w,h)/2);
    auto c = border ? stroke : fill;
    f.rect(x, y+r, w, h-2*r, c);
    for (int j = 0; j < r; ++j) {
        float dy = r-j-0.5f;
        float inset = r - std::sqrt(r*r - dy*dy);
        int n = int(inset);
        int alpha = int((1 - (inset-n))*15 + .5f);
        for (int row : {y+j,y+h-1-j}) {
            f.rect(x+n+1, row, w-2*n-2, 1, c);
            shade(f,x+n,row,c,alpha);
            shade(f,x+w-1-n,row,c,alpha);
        }
    }
    if (border) rounded_rect(f,x+1,y+1,w-2,h-2,r-1,fill);
}

void gradient_card(Framebuffer &f, int x, int y, int w, int h, int r,
                   uint16_t top, uint16_t bottom) {
    if (w <= 0 || h <= 0) return;
    r = std::clamp(r,0,std::min(w,h)/2);
    const int steps=std::max(1,h-1);
    for (int row=0; row<h; ++row) {
        const int corner = std::min(row,h-1-row);
        if (corner >= r) {
            f.gradient_row(x,y+row,w,top,bottom,row,steps);
            continue;
        }
        const float dy=r-corner-.5f, inset=r-std::sqrt(r*r-dy*dy);
        const int n=int(inset), alpha=int((1-(inset-n))*15+.5f);
        const auto edge=blend(top,bottom,(row*15+steps/2)/steps);
        f.gradient_row(x+n+1,y+row,w-2*n-2,top,bottom,row,steps);
        shade(f,x+n,y+row,edge,alpha);
        shade(f,x+w-1-n,y+row,edge,alpha);
    }
}
void circle(Framebuffer &f, int x, int y, int r, uint16_t color, bool filled) {
    if (r < 1) return;
    if (filled) {
        rounded_rect(f,x-r,y-r,2*r+1,2*r+1,r,color);
        return;
    }
    for (int j=-r; j<=r; ++j) {
        int i = int(std::sqrt(float(r*r-j*j))+.5f);
        for (int a : {-i,i}) {
            f.pixel(x+a,y+j,color);
            f.pixel(x+j,y+a,color);
        }
    }
}

void shortcut(Framebuffer &f,int x,int y,std::string_view key,std::string_view action) {
    int width = measure(key,Caption)+20;
    rounded_rect(f,x,y,width,26,7,panel(),true,divider());
    label(f,x+10,y+5,key,ink(),Caption);
    label(f,x+width+9,y+3,action,muted());
}

void checker_scrim(Framebuffer &f, int x, int y, int w, int h, int) {
    // A uniform backdrop avoids reading and blending a full frame on the P4.
    f.rect(x,y,w,h,scrim());
}

void status_bar(Framebuffer &f, std::string_view center, std::string_view right,
                int batteryPct, bool charging, bool batteryOnline, bool examLock, bool restricted,
                uint16_t examColor) {
    f.rect(0,0,kWidth,kStatusH,paper());
    f.rect(22,47,810,1,divider());
    // The block wordmark follows the enclosure lettering.
    for (int x : {24,43,62}) {
        f.rect(x,15,16,15,ink());
        f.rect(x+5,20,6,5,paper());
        if (x != 43) f.rect(x,29,5,6,ink());
    }
    f.rect(81,10,5,13,blue());
    f.rect(81,25,5,5,blue());
    label(f,108,14,center,ink(),Body,338);
    if (examLock || restricted) {
        rounded_rect(f,543,9,132,30,10,bar());
        label(f,556,14,examLock ? "Exam mode" : "Restricted",kWhite);
        if (examLock && examColor) {
            f.rect(0,0,kWidth,4,examColor);
            f.rect(0,kHeight-4,kWidth,4,examColor);
            f.rect(0,0,4,kHeight,examColor);
            f.rect(kWidth-4,0,4,kHeight,examColor);
        }
    } else if (!right.empty()) {
        auto hint = right.substr(0,right.find("  "));
        label(f,694-std::min(238,measure(hint,Caption)),15,hint,muted(),Caption,238);
    }
    auto pct = std::clamp(batteryPct,0,100);
    auto batteryInk = !batteryOnline ? muted() : charging ? positive_ink() : pct <= 15 ? warning_ink() : ink();
    text_right(f,786,14,batteryOnline ? std::to_string(pct)+"%" : "Offline",batteryInk);
    rounded_rect(f,796,15,32,17,5,paper(),true,batteryInk);
    f.rect(829,20,2,7,batteryInk);
    if (batteryOnline) rounded_rect(f,799,18,(26*pct+50)/100,11,2,batteryInk);
    if (charging && batteryOnline) label(f,711,14,"+",batteryInk);
}

void title(Framebuffer &f, std::string_view text) {
    label(f,24,57,text,ink(),Heading);
}

void play_icon(Framebuffer &f, int x, int y, uint16_t color) {
    for (int i=0; i<12; ++i) f.rect(x+i,y+i,2,22-2*i,color);
}

void tab_bar(Framebuffer &f, const Chrome &chrome) {
    if (!chrome.tabs || chrome.tabs_hidden || chrome.tab_count <= 0) return;
    const int count = std::min(chrome.tab_count,5);
    const int tw = 810/count;
    f.rect(6,432,842,44,paper());
    rounded_rect(f,22,433,810,42,14,panel());
    for (int i=0; i<count; ++i) {
        const int x = 22 + i*tw;
        const bool active = i==chrome.active;
        if (active) rounded_rect(f,x+3,436,tw-6,36,11,selection());
        std::string_view s = chrome.labels[i] ? chrome.labels[i] : "";
        label(f,x+std::max(8,(tw-measure(s))/2),444,s,active ? kWhite : muted(),Body,tw-16);
    }
}

void badge(Framebuffer &f, int x, int y, int number, bool selected, bool dim) {
    char key = number <= 9 ? '0'+number : 'A'+number-10;
    rounded_rect(f,x,y,21,21,6,selected ? kWhite : panel());
    std::string_view s(&key,1);
    label(f,x+(21-measure(s,Caption))/2,y+2,s,dim ? gray() : selected ? kBlue : muted(),Caption);
}

void option_row(Framebuffer &f,int x,int y,int w,int h,int option,std::string_view name,
                std::string_view value,bool selected,bool hasSub,int toggle,int scale) {
    if (selected) rounded_rect(f,x,y,w,h,9,selection());
    int tx=x+12;
    if (option>0) {
        badge(f,x+8,y+(h-21)/2,option,selected);
        tx=x+39;
    }
    Face face = scale==1 ? Caption : Body;
    int ty=y+(h-faces[face].height)/2;
    int reserve=12;
    if (toggle>=0) {
        const int px=x+w-52, py=y+(h-20)/2;
        rounded_rect(f,px,py,40,20,10,toggle ? 0x046b : gray());
        circle(f,px+(toggle ? 30 : 10),py+9,8,kWhite);
        reserve=62;
    } else if (!value.empty() || hasSub) {
        const int vw=std::min(measure(value,face),w/2-14);
        reserve+=vw+(hasSub ? 20 : 0);
        label(f,x+w-reserve,ty,value,selected ? kWhite : muted(),face,vw);
        if (hasSub) {
            f.line(x+w-18,y+h/2-5,x+w-13,y+h/2,selected ? kWhite : muted());
            f.line(x+w-18,y+h/2+5,x+w-13,y+h/2,selected ? kWhite : muted());
        }
    }
    label(f,tx,ty,name,selected ? kWhite : ink(),face,w-(tx-x)-reserve-6);
}

void popup_frame(Framebuffer &f, int x, int y, int w, int h, std::string_view heading) {
    rounded_rect(f,x,y+4,w,h,18,shadow());
    rounded_rect(f,x,y,w,h,18,paper());
    label(f,x+22,y+8,heading,ink(),Heading,w-44);
    f.rect(x+18,y+42,w-36,1,divider());
}

void hint_line(Framebuffer &f,int x,int y,std::string_view text,uint16_t color) {
    text_clipped(f,x,y,text,(kWidth-x-8)/6,color,1);
}

void app_icon(Framebuffer &f,int id,int cx,int cy,int,uint16_t color) {
    if (id==28) {
        rounded_rect(f,cx-18,cy-14,36,26,7,color);
        for(int i=0;i<7;++i) f.rect(cx-11,cy+11+i,8-i,1,color);
        for(int i=-1;i<=1;++i) rounded_rect(f,cx+9*i-2,cy-3,5,5,2,0x0473);
        return;
    }
    if (id<0 || id>=28) return;
    mask(f,cx-20,cy-20,assets::icons+id*800,40,40,color);
}
} // namespace pc::ui
