#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include <string>
namespace pc {
enum class Status { Ok, Unavailable, Blocked, Invalid, IoError };
const char *status_name(Status);
struct BoardConfig {
    bool matrix_qualified = false;
    bool peripherals_qualified = false;
    int revision = 0;
};
struct PinPlan {
    static constexpr std::array<int, 7> rows{20, 21, 22, 23, 28, 29, 30};
    static constexpr std::array<int, 7> columns{2, 3, 4, 5, 7, 8, 9};
    static constexpr int camera_enable = 31, display_enable = 47, lcd_reset = 32,
                         backlight_pwm = 33;
    static constexpr int charger_en1 = 45, charger_en2 = 46, battery_sense = 49;
    static constexpr int exam_led = 50; // U1 pad 78 sources D50 through R11.
    static constexpr int module_radio_reset = 54; // Waveshare internal C6 CHIP_PU.
};
// GPIO39-48 sit in the VDD_IO_5 domain powered by internal LDO VO4 (module pad 66).
// Espressif's hardware guidelines state the VO3/VO4 default output is 0, so this
// acquires VO4 at the module's intended 1.8 V before any GPIO39-48 use. Idempotent.
Status ensure_io5_domain();
// All raw matrix bits use SW1=bit0 ... SW49=bit48; true means closed.
class Board {
    BoardConfig config_;
    bool initialized_=false;

  public:
    explicit Board(BoardConfig c = {}) : config_(c) {}
    Status init();
    Status scan(std::array<bool, 49> &raw);
    Status peripheral(const char *name, bool enable);
    std::optional<int> battery_mv() const { return {}; } // ADC calibration/channel not approved
    const BoardConfig &config() const { return config_; }
};
} // namespace pc
