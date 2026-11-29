#pragma once

#include "esp_lcd_mipi_dsi.h"
#include "esp_ldo_regulator.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "pc/display.hpp"

namespace pc {
class FocusDisplay final : public Display {
    esp_ldo_channel_handle_t phy_ = nullptr;
    esp_lcd_dsi_bus_handle_t bus_ = nullptr;
    esp_lcd_panel_io_handle_t commands_ = nullptr;
    esp_lcd_panel_handle_t panel_ = nullptr;
    StaticSemaphore_t frame_storage_{};
    SemaphoreHandle_t completed_ = nullptr;
    void *scanout_[2]{};
    unsigned write_index_ = 1;
    bool rails_ = false;
    bool pins_touched_ = false;
    bool scanning_ = false;
    bool update_pending_ = false;
    bool first_frame_ = false;
    bool clockwise_ = true;
    bool pwm_ = false;
    bool blanked_ = false;

    bool await_frame();
    esp_err_t initialize_panel();
    void stop_light();

  public:
    bool scanning() const { return scanning_; }
    bool rails_enabled() const { return rails_; }
    esp_err_t enable_rails();
    esp_err_t start(bool clockwise);
    esp_err_t stop();
    Status present(const Framebuffer &, int x, int y, int w, int h) override;
    Status sleep(bool) override;
    Status brightness(unsigned) override;
};
} // namespace pc
