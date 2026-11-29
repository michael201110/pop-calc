#include "pc/board.hpp"
#include "pc/matrix_scan.hpp"
#include <cstring>
#ifdef ESP_PLATFORM
#include "driver/gpio.h"
#include "esp_rom_sys.h"
#endif
namespace pc {
const char *status_name(Status s) {
    switch (s) {
    case Status::Ok:
        return "OK";
    case Status::Unavailable:
        return "UNAVAILABLE";
    case Status::Blocked:
        return "BLOCKED";
    case Status::Invalid:
        return "INVALID";
    default:
        return "IO ERROR";
    }
}
Status Board::init() {
#ifdef ESP_PLATFORM
    if (!config_.matrix_qualified)
        return Status::Blocked;
    for (int pin : PinPlan::rows) {
        gpio_config_t c{};
        c.pin_bit_mask = 1ULL << pin;
        c.mode = GPIO_MODE_OUTPUT_OD;
        // Preload high (open drain released) before selecting output mode.
        if (gpio_set_level(static_cast<gpio_num_t>(pin), 1) != ESP_OK || gpio_config(&c) != ESP_OK)
            return Status::IoError;
    }
    for (int pin : PinPlan::columns) {
        gpio_config_t c{};
        c.pin_bit_mask = 1ULL << pin;
        c.mode = GPIO_MODE_INPUT;
        if (gpio_config(&c) != ESP_OK)
            return Status::IoError;
    }
    // Never configure GPIO39–48 here: LDO4 reset voltage remains unqualified.
    initialized_=true;return Status::Ok;
#else
    return Status::Unavailable;
#endif
}
Status Board::scan(std::array<bool, 49> &raw) {
    raw.fill(false);
#ifdef ESP_PLATFORM
    if (!config_.matrix_qualified)
        return Status::Blocked;
    if(!initialized_)return Status::Unavailable;
    class GpioBus final:public MatrixBus {
      public:
        Status row(unsigned r,bool released) override {return gpio_set_level(static_cast<gpio_num_t>(PinPlan::rows[r]),released?1:0)==ESP_OK?Status::Ok:Status::IoError;}
        Status columns(unsigned &bits) override {
            bits=0;for(unsigned c=0;c<7;++c)bits|=unsigned(gpio_get_level(static_cast<gpio_num_t>(PinPlan::columns[c])))<<c;
            return Status::Ok;
        }
        void settle() override {esp_rom_delay_us(30);}
    } bus;
    return scan_matrix(bus,raw);
#else
    return Status::Unavailable;
#endif
}
Status Board::peripheral(const char *name, bool enable) {
    if (std::strcmp(name, "camera") && std::strcmp(name, "display"))
        return Status::Invalid;
    (void)enable;
    // No qualified complete rail/sequence exists. Even turning a precursor on is denied.
    return Status::Blocked;
}
} // namespace pc
