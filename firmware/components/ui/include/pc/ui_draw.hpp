#pragma once
#include "pc/display.hpp"
#include <string>
#include <string_view>

namespace pc::ui {
// RGB565 interface palette. Exam colours remain independent.
inline constexpr uint16_t kBar = 0x222b;
inline constexpr uint16_t kBlack = 0x10e5;
inline constexpr uint16_t kWhite = 0xffff;
inline constexpr uint16_t kBlue = 0x21bd;
inline constexpr uint16_t kTitleBlue = kBlack;
inline constexpr uint16_t kCyan = 0x07ff;
inline constexpr uint16_t kRed = 0xd12a;
inline constexpr uint16_t kGreen = 0x07e0;
inline constexpr uint16_t kDarkGreen = 0x03ed;
inline constexpr uint16_t kMagenta = 0xf81f;
inline constexpr uint16_t kYellow = 0xffe0;
inline constexpr uint16_t kOrange = 0xf447;
inline constexpr uint16_t kGray = 0xb617;
inline constexpr uint16_t kLight = 0xe73e;
inline constexpr uint16_t kMuted = 0x52ee;
inline constexpr uint16_t kPanel = 0xf7bf;
inline constexpr uint16_t kAccent = 0x0276;
inline constexpr uint16_t kPaleBlue = 0xe75f;

// Scoped on the render owner; graph workers and host probes do not inherit it.
inline thread_local bool dark_palette = false;
class ThemeScope {
    bool previous_;
  public:
    explicit ThemeScope(bool dark) : previous_(dark_palette) { dark_palette=dark; }
    ThemeScope(const ThemeScope &)=delete;
    ~ThemeScope() { dark_palette=previous_; }
};
inline constexpr uint16_t rgb565(unsigned r,unsigned g,unsigned b) {
    return uint16_t((r>>3)<<11|(g>>2)<<5|(b>>3));
}
inline constexpr uint16_t paper_color(bool dark) { return dark?rgb565(17,21,29):kWhite; }
inline uint16_t paper() { return paper_color(dark_palette); }
inline uint16_t ink() { return dark_palette?rgb565(236,242,251):kBlack; }
inline uint16_t muted() { return dark_palette?rgb565(166,181,199):kMuted; }
inline uint16_t panel() { return dark_palette?rgb565(28,36,49):kPanel; }
inline uint16_t divider() { return dark_palette?rgb565(58,71,89):kLight; }
inline uint16_t gray() { return dark_palette?rgb565(109,124,144):kGray; }
inline uint16_t blue() { return dark_palette?rgb565(123,180,255):kBlue; }
inline uint16_t selection() { return dark_palette?rgb565(36,72,129):kBlue; }
inline uint16_t selected_surface() { return dark_palette?rgb565(25,45,72):kPaleBlue; }
inline uint16_t bar() { return dark_palette?rgb565(35,49,68):kBar; }
inline uint16_t accent() { return dark_palette?rgb565(77,214,190):kAccent; }
inline uint16_t warning_ink() { return dark_palette?rgb565(255,129,140):kRed; }
inline uint16_t positive_ink() { return dark_palette?rgb565(100,225,167):kDarkGreen; }
inline uint16_t scrim() { return dark_palette?rgb565(9,12,18):0xd6bc; }
inline uint16_t shadow() { return dark_palette?rgb565(5,8,13):0xbdd9; }

enum Face { Caption, Body, Heading, DisplayFace };
int measure(std::string_view, Face face = Body);
void label(Framebuffer &, int x, int y, std::string_view, uint16_t, Face face = Body, int limit = 854);
void shortcut(Framebuffer &, int x, int y, std::string_view key, std::string_view action);
inline constexpr int kWidth = 854;
inline constexpr int kHeight = 480;
inline constexpr int kStatusH = 48;
inline constexpr int kTabH = 48;
inline constexpr int kTitleY = 54;
inline constexpr int kContentTop = 96;

struct Chrome {
    bool tabs = false;
    bool tabs_hidden = false;
    int tab_count = 0;
    int active = 0;
    const char* labels[5]{};
};

std::string truncate(std::string_view s, int maxChars);
void text_clipped(Framebuffer &f, int x, int y, std::string_view s, int maxChars,
                  uint16_t color, int scale = 2);
void text_right(Framebuffer &f, int right, int y, std::string_view s, uint16_t color, int scale = 2);
void rounded_rect(Framebuffer &f, int x, int y, int w, int h, int radius, uint16_t fill,
                  bool border = false, uint16_t borderColor = ink());
void gradient_card(Framebuffer &f, int x, int y, int w, int h, int radius,
                   uint16_t top, uint16_t bottom);
void circle(Framebuffer &f, int x, int y, int r, uint16_t color, bool filled = true);
void checker_scrim(Framebuffer &f, int x, int y, int w, int h, int cell = 8);
void status_bar(Framebuffer &f, std::string_view center, std::string_view right,
                int batteryPct, bool charging, bool batteryOnline, bool examLock, bool restricted,
                uint16_t examColor = 0);
void title(Framebuffer &f, std::string_view text);
void tab_bar(Framebuffer &f, const Chrome &chrome);
void play_icon(Framebuffer &f, int x, int y, uint16_t color);
void badge(Framebuffer &f, int x, int y, int number, bool selected, bool dim = false);
// Numbered action with an optional trailing value or switch.
void option_row(Framebuffer &f, int x, int y, int w, int h, int option, std::string_view label,
                std::string_view value, bool selected, bool hasSub = false,
                int toggle = -1, int scale = 2);
void popup_frame(Framebuffer &f, int x, int y, int w, int h, std::string_view heading);
void hint_line(Framebuffer &f, int x, int y, std::string_view text, uint16_t color = muted());
void app_icon(Framebuffer &f, int id, int cx, int cy, int size, uint16_t color);
} // namespace pc::ui
