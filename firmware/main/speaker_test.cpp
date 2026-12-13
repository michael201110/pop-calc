#include "speaker_test.hpp"

#include "driver/gpio.h"
#include "driver/i2s_std.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "pc/board.hpp"

#include <algorithm>
#include <array>
#include <cstdint>

namespace {
constexpr gpio_num_t clock_pin = GPIO_NUM_39;
constexpr gpio_num_t frame_pin = GPIO_NUM_40;
constexpr gpio_num_t data_pin = GPIO_NUM_41;
constexpr gpio_num_t enable_pin = GPIO_NUM_42;

constexpr unsigned sample_rate = 16'000;
constexpr unsigned block_frames = 64;
constexpr unsigned tone_frames = sample_rate / 10;
constexpr unsigned fade_frames = sample_rate / 200;
static_assert(tone_frames % block_frames == 0);

// One period at 2 kHz. The maximum PCM amplitude is one eighth of full scale.
constexpr std::array<int16_t, 8> tone{0, 2896, 4096, 2896, 0, -2896, -4096, -2896};

esp_err_t write_block(i2s_chan_handle_t channel,
                      const std::array<int16_t, 2 * block_frames> &block) {
    std::size_t written = 0;
    const esp_err_t status = i2s_channel_write(channel, block.data(), sizeof(block), &written, 100);
    if (status != ESP_OK)
        return status;
    return written == sizeof(block) ? ESP_OK : ESP_ERR_TIMEOUT;
}

esp_err_t stream_test(i2s_chan_handle_t channel) {
    std::array<int16_t, 2 * block_frames> block{};
    // Establish the clocks and send silence while the amplifier is shut down.
    esp_err_t status = write_block(channel, block);
    if (status != ESP_OK)
        return status;
    status = gpio_set_level(enable_pin, 1);
    if (status != ESP_OK)
        return status;
    for (unsigned i = 0; i < 8 && status == ESP_OK; ++i)
        status = write_block(channel, block);

    for (unsigned offset = 0; offset < tone_frames && status == ESP_OK; offset += block_frames) {
        for (unsigned i = 0; i < block_frames; ++i) {
            const unsigned sample = offset + i;
            const unsigned fade = std::min({sample, tone_frames - 1 - sample, fade_frames});
            const auto level = static_cast<int16_t>(
                tone[sample % tone.size()] * static_cast<int>(fade) / static_cast<int>(fade_frames));
            block[2 * i] = level;
            block[2 * i + 1] = level;
        }
        status = write_block(channel, block);
    }

    block.fill(0);
    for (unsigned i = 0; i < 3 && status == ESP_OK; ++i)
        status = write_block(channel, block);
    if (status == ESP_OK)
        vTaskDelay(pdMS_TO_TICKS(30) + 1);
    return status;
}
} // namespace

esp_err_t initialize_speaker_mute() {
    gpio_config_t shutdown{};
    shutdown.pin_bit_mask = 1ULL << enable_pin;
    shutdown.mode = GPIO_MODE_INPUT_OUTPUT;
    const esp_err_t status = gpio_set_level(enable_pin, 0);
    if (status != ESP_OK)
        return status;
    const esp_err_t configured = gpio_config(&shutdown);
    if (configured != ESP_OK)
        return configured;
    return gpio_get_level(enable_pin) == 0 ? ESP_OK : ESP_ERR_INVALID_STATE;
}

esp_err_t play_speaker_test() {
    if (pc::ensure_io5_domain() != pc::Status::Ok)
        return ESP_ERR_INVALID_STATE;
    esp_err_t status = initialize_speaker_mute();
    if (status != ESP_OK)
        return status;

    i2s_chan_handle_t channel = nullptr;
    i2s_chan_config_t channel_config = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_AUTO, I2S_ROLE_MASTER);
    // 4 ms per block and an 8 ms DMA queue keep the diagnostic latency bounded.
    channel_config.dma_desc_num = 2;
    channel_config.dma_frame_num = block_frames;
    channel_config.auto_clear_after_cb = true;
    status = i2s_new_channel(&channel_config, &channel, nullptr);
    if (status != ESP_OK)
        return status;

    i2s_std_config_t config{};
    config.clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(sample_rate);
    config.slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
    config.gpio_cfg.mclk = I2S_GPIO_UNUSED;
    config.gpio_cfg.bclk = clock_pin;
    config.gpio_cfg.ws = frame_pin;
    config.gpio_cfg.dout = data_pin;
    config.gpio_cfg.din = I2S_GPIO_UNUSED;
    status = i2s_channel_init_std_mode(channel, &config);
    if (status == ESP_OK)
        status = i2s_channel_enable(channel);
    if (status == ESP_OK) {
        status = stream_test(channel);
        const esp_err_t muted = gpio_set_level(enable_pin, 0);
        const bool mute_readback = gpio_get_level(enable_pin) == 0;
        const esp_err_t disabled = i2s_channel_disable(channel);
        if (muted != ESP_OK)
            status = muted;
        else if (!mute_readback)
            status = ESP_ERR_INVALID_STATE;
        else if (status == ESP_OK)
            status = disabled;
    }
    const esp_err_t released = i2s_del_channel(channel);
    return status == ESP_OK ? released : status;
}
