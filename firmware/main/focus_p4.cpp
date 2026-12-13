#include "focus_p4.hpp"

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_attr.h"
#include "esp_heap_caps.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_log.h"
#include "freertos/task.h"
#include "pc/board.hpp"
#include "pc/focus_geometry.hpp"
#include "popcalc_focus_init.hpp"

namespace pc {
namespace {
constexpr const char *tag = "focus_e30ra";
constexpr auto enable_pin = gpio_num_t(PinPlan::display_enable);
constexpr auto reset_pin = gpio_num_t(PinPlan::lcd_reset);
constexpr auto light_pin = gpio_num_t(PinPlan::backlight_pwm);
constexpr auto pwm_mode = LEDC_LOW_SPEED_MODE;
constexpr auto pwm_timer = LEDC_TIMER_0;
constexpr auto pwm_channel = LEDC_CHANNEL_0;
constexpr unsigned maximum_test_duty = 20;

void delay_ms(unsigned milliseconds) {
    // Round up, with a tick of margin for a delay scheduled mid-tick.
    if (milliseconds)
        vTaskDelay(pdMS_TO_TICKS(milliseconds) + 1);
}

bool IRAM_ATTR frame_complete(esp_lcd_panel_handle_t, esp_lcd_dpi_panel_event_data_t *, void *context) {
    BaseType_t wake = pdFALSE;
    xSemaphoreGiveFromISR(static_cast<SemaphoreHandle_t>(context), &wake);
    return wake == pdTRUE;
}
} // namespace

esp_err_t FocusDisplay::enable_rails() {
    if (rails_ || phy_ || bus_ || commands_ || panel_)
        return ESP_ERR_INVALID_STATE;
    if (heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) < focus::scan_bytes * 3)
        return ESP_ERR_NO_MEM;

    // GPIO47 sits in the VDD_IO_5 (VO4) domain; Espressif states the VO4 default
    // output is 0, so acquire it at the module's intended 1.8 V first.
    if (ensure_io5_domain() != Status::Ok)
        return ESP_ERR_INVALID_STATE;
    gpio_set_level(enable_pin, 0);
    gpio_set_level(reset_pin, 0);
    gpio_set_level(light_pin, 0);
    gpio_config_t pins{};
    pins.pin_bit_mask = (1ULL << enable_pin) | (1ULL << reset_pin) | (1ULL << light_pin);
    pins.mode = GPIO_MODE_OUTPUT;
    const auto gpio_status = gpio_config(&pins);
    if (gpio_status != ESP_OK)
        return gpio_status;
    pins_touched_ = true;
    const auto enabled = gpio_set_level(enable_pin, 1);
    if (enabled != ESP_OK) {
        stop();
        return enabled;
    }
    delay_ms(20);
    rails_ = true;
    return ESP_OK;
}

esp_err_t FocusDisplay::start(bool clockwise) {
    if (!rails_ || scanning_ || phy_ || bus_ || commands_ || panel_)
        return ESP_ERR_INVALID_STATE;
    clockwise_ = clockwise;
    const auto status = initialize_panel();
    if (status != ESP_OK) {
        stop();
        return status;
    }
    scanning_ = true;
    return ESP_OK;
}

esp_err_t FocusDisplay::initialize_panel() {
    // The module's approved D-PHY rail must be connected to LDO3. The 2.5 V
    // setting is for the PHY and is independent of both LCD logic supplies.
    esp_ldo_channel_config_t ldo{};
    ldo.chan_id = 3;
    ldo.voltage_mv = 2500;
    ldo.voltage_stable_delay_us = 1000;
    auto status = esp_ldo_acquire_channel(&ldo, &phy_);
    if (status != ESP_OK) return status;

    esp_lcd_dsi_bus_config_t dsi{};
    dsi.bus_id = 0;
    dsi.num_data_lanes = 2;
    // The vendor timings require 372 Mbit/s/lane before packet overhead.
    dsi.lane_bit_rate_mbps = 500;
    status = esp_lcd_new_dsi_bus(&dsi, &bus_);
    if (status != ESP_OK) return status;

    esp_lcd_dbi_io_config_t dbi{};
    dbi.virtual_channel = 0;
    dbi.lcd_cmd_bits = 8;
    dbi.lcd_param_bits = 8;
    status = esp_lcd_new_panel_io_dbi(bus_, &dbi, &commands_);
    if (status != ESP_OK) return status;

    status = gpio_set_level(reset_pin, 1);
    if (status != ESP_OK) return status;
    delay_ms(1);
    status = gpio_set_level(reset_pin, 0);
    if (status != ESP_OK) return status;
    delay_ms(10);
    status = gpio_set_level(reset_pin, 1);
    if (status != ESP_OK) return status;
    delay_ms(120);

    for (const auto &packet : focus::initialization) {
        const void *payload = packet.size ? packet.payload : nullptr;
        status = esp_lcd_panel_io_tx_param(commands_, packet.command, payload, packet.size);
        if (status != ESP_OK) return status;
        delay_ms(packet.wait_ms);
    }

    esp_lcd_dpi_panel_config_t dpi{};
    dpi.virtual_channel = 0;
    dpi.dpi_clk_src = MIPI_DSI_DPI_CLK_SRC_DEFAULT;
    dpi.dpi_clock_freq_mhz = 31;
    dpi.in_color_format = LCD_COLOR_FMT_RGB888;
    dpi.out_color_format = LCD_COLOR_FMT_RGB888;
    dpi.num_fbs = 2;
    dpi.video_timing.h_size = focus::portrait_width;
    dpi.video_timing.v_size = focus::portrait_height;
    dpi.video_timing.hsync_pulse_width = 4;
    dpi.video_timing.hsync_back_porch = 40;
    dpi.video_timing.hsync_front_porch = 20;
    dpi.video_timing.vsync_pulse_width = 4;
    dpi.video_timing.vsync_back_porch = 60;
    dpi.video_timing.vsync_front_porch = 30;
    status = esp_lcd_new_panel_dpi(bus_, &dpi, &panel_);
    if (status != ESP_OK) return status;
    status = esp_lcd_dpi_panel_get_frame_buffer(panel_, 2, &scanout_[0], &scanout_[1]);
    if (status != ESP_OK) return status;
    completed_ = xSemaphoreCreateBinaryStatic(&frame_storage_);
    if (!completed_) return ESP_ERR_NO_MEM;

    esp_lcd_dpi_panel_event_callbacks_t callbacks{};
    callbacks.on_frame_buf_complete = frame_complete;
    status = esp_lcd_dpi_panel_register_event_callbacks(panel_, &callbacks, completed_);
    if (status != ESP_OK) return status;
    write_index_ = 1;
    return esp_lcd_panel_init(panel_);
}

bool FocusDisplay::await_frame() {
    xSemaphoreTake(completed_, 0);
    // A completion may already have entered its ISR before the buffer swap.
    // Wait two fresh callbacks before reusing the other DMA buffer.
    return xSemaphoreTake(completed_, pdMS_TO_TICKS(40)) == pdTRUE &&
           xSemaphoreTake(completed_, pdMS_TO_TICKS(40)) == pdTRUE;
}

Status FocusDisplay::present(const Framebuffer &frame, int x, int y, int width, int height) {
    if (!scanning_ || blanked_)
        return Status::Blocked;
    if (!frame.ready() || frame.width() != focus::landscape_width || frame.height() != focus::landscape_height ||
        width <= 0 || height <= 0 || x < 0 || y < 0 || x > frame.width() - width || y > frame.height() - height)
        return Status::Invalid;
    if (update_pending_ && !await_frame()) {
        stop_light();
        first_frame_ = false;
        ESP_LOGE(tag, "No DPI frame completion. Backlight switched off.");
        return Status::IoError;
    }

    // A dirty update still uses a full buffer swap. Both buffers always hold
    // complete images and the source remains owned by the calculator runtime.
    auto *target = static_cast<uint8_t *>(scanout_[write_index_]);
    focus::rotate_rgb565_to_scanout(frame.data(), target, clockwise_);
    const auto status = esp_lcd_panel_draw_bitmap(panel_, 0, 0, focus::portrait_width, focus::portrait_height, target);
    if (status != ESP_OK) {
        stop_light();
        first_frame_ = false;
        return Status::IoError;
    }
    write_index_ ^= 1;
    update_pending_ = true;
    return Status::Ok;
}

Status FocusDisplay::brightness(unsigned percent) {
    if (percent == 0) {
        stop_light();
        return Status::Ok;
    }
    if (percent < 5 || percent > maximum_test_duty)
        return Status::Invalid;
    if (!scanning_ || blanked_ || !update_pending_)
        return Status::Blocked;
    if (!first_frame_) {
        first_frame_ = await_frame();
        if (!first_frame_)
            return Status::IoError;
    }
    if (!pwm_) {
        ledc_timer_config_t timer{};
        timer.speed_mode = pwm_mode;
        timer.duty_resolution = LEDC_TIMER_10_BIT;
        timer.timer_num = pwm_timer;
        timer.freq_hz = 20'000;
        timer.clk_cfg = LEDC_AUTO_CLK;
        if (ledc_timer_config(&timer) != ESP_OK)
            return Status::IoError;
        ledc_channel_config_t channel{};
        channel.gpio_num = light_pin;
        channel.speed_mode = pwm_mode;
        channel.channel = pwm_channel;
        channel.timer_sel = pwm_timer;
        if (ledc_channel_config(&channel) != ESP_OK)
            return Status::IoError;
        pwm_ = true;
    }
    if (ledc_set_duty(pwm_mode, pwm_channel, (1024 * percent) / 100) != ESP_OK ||
        ledc_update_duty(pwm_mode, pwm_channel) != ESP_OK) {
        stop_light();
        return Status::IoError;
    }
    return Status::Ok;
}

void FocusDisplay::stop_light() {
    if (pwm_) {
        ledc_stop(pwm_mode, pwm_channel, 0);
        pwm_ = false;
    }
    if (pins_touched_)
        gpio_set_level(light_pin, 0);
}

Status FocusDisplay::sleep(bool value) {
    if (!scanning_) return Status::Blocked;
    if (value) {
        stop_light();
        first_frame_ = false;
    }
    blanked_ = value;
    return Status::Ok;
}

esp_err_t FocusDisplay::stop() {
    stop_light();
    scanning_ = false;
    if (pins_touched_)
        gpio_set_level(reset_pin, 0);

    // Stop DSI before shutting down the panel's VCI and IOVCC supplies.
    esp_err_t status = ESP_OK;
    if (panel_) {
        status = esp_lcd_panel_del(panel_);
        if (status == ESP_OK) panel_ = nullptr;
    }
    if (!panel_ && commands_) {
        status = esp_lcd_panel_io_del(commands_);
        if (status == ESP_OK) commands_ = nullptr;
    }
    if (!commands_ && !panel_ && bus_) {
        status = esp_lcd_del_dsi_bus(bus_);
        if (status == ESP_OK) bus_ = nullptr;
    }
    if (!bus_ && phy_) {
        status = esp_ldo_release_channel(phy_);
        if (status == ESP_OK) phy_ = nullptr;
    }
    // ST7701S requires reset low for at least 120 ms before power removal
    // when the panel may still be in Sleep Out.
    if (rails_)
        delay_ms(120);
    if (pins_touched_)
        gpio_set_level(enable_pin, 0);
    rails_ = update_pending_ = first_frame_ = blanked_ = false;
    if (!panel_ && completed_) {
        vSemaphoreDelete(completed_);
        completed_ = nullptr;
    }
    scanout_[0] = scanout_[1] = nullptr;
    return status;
}
} // namespace pc
