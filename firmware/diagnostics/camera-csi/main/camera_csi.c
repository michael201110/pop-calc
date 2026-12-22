#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_cache.h"
#include "esp_cam_ctlr.h"
#include "esp_cam_ctlr_csi.h"
#include "esp_cam_sensor.h"
#include "esp_heap_caps.h"
#include "esp_ldo_regulator.h"
#include "esp_sccb_i2c.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "ov5647.h"
#include "camera_csi_shared.h"

enum {
    SENSOR_WIDTH = 800,
    SENSOR_HEIGHT = 640,
    FRAME_SIZE = SENSOR_WIDTH * SENSOR_HEIGHT,
    TILE_SIZE = 8,
    SENSOR_ADDRESS = 0x36,
    REFERENCE_CLOCK_MHZ = 24,
    REFERENCE_LANE_RATE_MBPS = 400,
};

static const gpio_num_t camera_power = GPIO_NUM_31;
static const char mode_name[] = "MIPI_2lane_24Minput_RAW8_800x640_50fps";

typedef struct {
    SemaphoreHandle_t finished;
    size_t dma_bytes;
    volatile uint32_t errors;
} capture_state_t;

static bool IRAM_ATTR frame_finished(esp_cam_ctlr_handle_t handle,
                                     esp_cam_ctlr_trans_t *transfer, void *context)
{
    (void)handle;
    capture_state_t *state = context;
    state->dma_bytes = transfer->received_size;
    BaseType_t woke = pdFALSE;
    xSemaphoreGiveFromISR(state->finished, &woke);
    return woke == pdTRUE;
}

static bool IRAM_ATTR record_error(esp_cam_ctlr_handle_t handle,
                                   const esp_cam_ctlr_error_event_data_t *data, void *context)
{
    (void)handle;
    capture_state_t *state = context;
    state->errors |= data->csi_host_err_evts;
    return false;
}

static const esp_cam_sensor_format_t *find_format(esp_cam_sensor_device_t *sensor)
{
    esp_cam_sensor_format_array_t formats = {0};
    if (esp_cam_sensor_query_format(sensor, &formats) != ESP_OK) {
        return NULL;
    }
    for (size_t index = 0; index < formats.count; ++index) {
        const esp_cam_sensor_format_t *candidate = &formats.format_array[index];
        if (strcmp(candidate->name, mode_name) == 0 &&
            candidate->width == SENSOR_WIDTH && candidate->height == SENSOR_HEIGHT &&
            candidate->format == ESP_CAM_SENSOR_PIXFORMAT_RAW8 &&
            candidate->port == ESP_CAM_SENSOR_MIPI_CSI && candidate->xclk == REFERENCE_CLOCK_MHZ * 1000000 &&
            candidate->mipi_info.lane_num == 2 &&
            candidate->mipi_info.mipi_clk == REFERENCE_LANE_RATE_MBPS * 1000000ULL) {
            return candidate;
        }
    }
    return NULL;
}

static void send_thumbnail(const uint8_t *frame)
{
    static const char hex[] = "0123456789abcdef";
    enum { width = SENSOR_WIDTH / TILE_SIZE, height = SENSOR_HEIGHT / TILE_SIZE };
    char row[2 * width + 1];
    uint32_t checksum = UINT32_C(2166136261);
    row[sizeof row - 1] = '\0';
    printf("POPCALC_GRAY8_BEGIN %u %u\n", width, height);
    for (unsigned y = 0; y < SENSOR_HEIGHT; y += TILE_SIZE) {
        for (unsigned x = 0; x < SENSOR_WIDTH; x += TILE_SIZE) {
            unsigned sum = 0;
            for (unsigned dy = 0; dy < TILE_SIZE; ++dy) {
                for (unsigned dx = 0; dx < TILE_SIZE; ++dx) {
                    sum += frame[(y + dy) * SENSOR_WIDTH + x + dx];
                }
            }
            const unsigned sample = (sum + TILE_SIZE * TILE_SIZE / 2) / (TILE_SIZE * TILE_SIZE);
            const unsigned column = x / TILE_SIZE;
            checksum = (checksum ^ sample) * UINT32_C(16777619);
            row[2 * column] = hex[sample >> 4];
            row[2 * column + 1] = hex[sample & 15];
        }
        puts(row);
        if ((y / TILE_SIZE) % 8 == 7) {
            vTaskDelay(1);
        }
    }
    printf("POPCALC_GRAY8_END %08lx\n", (unsigned long)checksum);
}

static esp_err_t verify_frame(const uint8_t *frame, bool pattern)
{
    unsigned minimum = 255;
    unsigned maximum = 0;
    bool overwritten[2] = {false};
    uint32_t checksum = UINT32_C(2166136261);
    for (size_t offset = 0; offset < FRAME_SIZE; ++offset) {
        const unsigned value = frame[offset];
        const bool bottom_half = offset >= FRAME_SIZE / 2;
        if (value != (bottom_half ? 0xbc : 0x35)) {
            overwritten[bottom_half] = true;
        }
        if (value < minimum) {
            minimum = value;
        }
        if (value > maximum) {
            maximum = value;
        }
        checksum = (checksum ^ value) * UINT32_C(16777619);
    }
    printf("RAW8 %ux%u range=%u..%u fnv1a=%08lx\n",
           SENSOR_WIDTH, SENSOR_HEIGHT, minimum, maximum, (unsigned long)checksum);
    if (!overwritten[0] || !overwritten[1]) {
        puts("DMA left part of the camera buffer untouched");
        return ESP_ERR_INVALID_RESPONSE;
    }
    if (!pattern) {
        return ESP_OK;
    }

    // Vertical bar interiors should be stable down the image. The inset avoids
    // optical blanking and bar boundaries, and 8x8 averages suppress Bayer phase.
    unsigned lowest = 255;
    unsigned highest = 0;
    unsigned consistent_bars = 0;
    for (unsigned bar = 0; bar < 8; ++bar) {
        unsigned samples[3] = {0};
        for (unsigned section = 0; section < 3; ++section) {
            const unsigned x0 = bar * SENSOR_WIDTH / 8 + SENSOR_WIDTH / 16;
            const unsigned y0 = (section + 1) * SENSOR_HEIGHT / 4;
            for (unsigned dy = 0; dy < TILE_SIZE; ++dy) {
                for (unsigned dx = 0; dx < TILE_SIZE; ++dx) {
                    samples[section] += frame[(y0 + dy) * SENSOR_WIDTH + x0 + dx];
                }
            }
            samples[section] /= TILE_SIZE * TILE_SIZE;
        }
        int top_error = (int)samples[0] - (int)samples[1];
        int bottom_error = (int)samples[2] - (int)samples[1];
        if (top_error >= -10 && top_error <= 10 && bottom_error >= -10 && bottom_error <= 10) {
            ++consistent_bars;
        }
        if (samples[1] < lowest) {
            lowest = samples[1];
        }
        if (samples[1] > highest) {
            highest = samples[1];
        }
    }
    printf("Color bar screen: %u/8 stable columns, luminance span=%u\n",
           consistent_bars, highest - lowest);
    return consistent_bars >= 6 && highest - lowest >= 40 ? ESP_OK : ESP_ERR_INVALID_RESPONSE;
}

static void note_cleanup(esp_err_t *result, esp_err_t cleanup, const char *stage)
{
    if (cleanup != ESP_OK) {
        printf("Cleanup %s: %s\n", stage, esp_err_to_name(cleanup));
        if (*result == ESP_OK) {
            *result = cleanup;
        }
    }
}

static esp_err_t take_frame(int clock_mhz, bool pattern)
{
    // Static storage also keeps the callbacks valid if the SDK cannot shut down
    // a peripheral and the operator has to reset this one-shot image.
    static capture_state_t state;
    i2c_master_bus_handle_t bus = NULL;
    esp_sccb_io_handle_t sccb = NULL;
    esp_cam_sensor_device_t *sensor = NULL;
    esp_cam_ctlr_handle_t csi = NULL;
    esp_ldo_channel_handle_t ldo = NULL;
    uint8_t *frame = NULL;
    bool enabled = false;
    bool started = false;
    bool stream_attempted = false;
    const char *stage = "capture semaphore";
    esp_err_t result = ESP_ERR_NO_MEM;
    state.finished = xSemaphoreCreateBinary();
    if (!state.finished) {
        goto finish;
    }

    #define STEP(label, call) do { stage = label; result = (call); if (result != ESP_OK) goto finish; } while (0)
    const i2c_master_bus_config_t bus_config = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = GPIO_NUM_10,
        .scl_io_num = GPIO_NUM_11,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
    };
    STEP("SCCB bus", i2c_new_master_bus(&bus_config, &bus));
    const sccb_i2c_config_t sccb_config = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = SENSOR_ADDRESS,
        .scl_speed_hz = 100000,
    };
    STEP("SCCB device", sccb_new_i2c_io(bus, &sccb_config, &sccb));
    esp_cam_sensor_config_t sensor_config = {
        .sccb_handle = sccb,
        .reset_pin = -1,
        .pwdn_pin = -1,
        .xclk_pin = -1,
        .sensor_port = ESP_CAM_SENSOR_MIPI_CSI,
    };

    const esp_ldo_channel_config_t ldo_config = {.chan_id = 3, .voltage_mv = 2500};
    STEP("CSI D-PHY 2.5 V", esp_ldo_acquire_channel(&ldo_config, &ldo));
    STEP("enable camera rail", gpio_set_level(camera_power, 1));
    vTaskDelay(pdMS_TO_TICKS(120));
    stage = "OV5647 detection";
    sensor = ov5647_detect(&sensor_config);
    result = ESP_ERR_NOT_FOUND;
    if (!sensor) {
        goto finish;
    }
    stage = "pinned RAW8 format";
    const esp_cam_sensor_format_t *format = find_format(sensor);
    result = ESP_ERR_NOT_SUPPORTED;
    if (!format) {
        goto finish;
    }
    STEP("OV5647 configuration", esp_cam_sensor_set_format(sensor, format));
    int dial = pattern;
    STEP("sensor pattern selector", esp_cam_sensor_ioctl(sensor, ESP_CAM_SENSOR_IOC_S_TEST_PATTERN, &dial));

    int rate_mbps = (REFERENCE_LANE_RATE_MBPS * clock_mhz + REFERENCE_CLOCK_MHZ / 2) / REFERENCE_CLOCK_MHZ;
    printf("CSI2 RAW8 %ux%u, 2 lanes, receiver %d Mbit/s per lane, declared sensor clock %d MHz\n",
           SENSOR_WIDTH, SENSOR_HEIGHT, rate_mbps, clock_mhz);
    const esp_cam_ctlr_csi_config_t csi_config = {
        .ctlr_id = 0,
        .h_res = SENSOR_WIDTH,
        .v_res = SENSOR_HEIGHT,
        .data_lane_num = 2,
        .lane_bit_rate_mbps = rate_mbps,
        .input_data_color_type = CAM_CTLR_COLOR_RAW8,
        .output_data_color_type = CAM_CTLR_COLOR_RAW8,
        .queue_items = 1,
    };
    STEP("CSI allocation", esp_cam_new_csi_ctlr(&csi_config, &csi));
    stage = "PSRAM DMA buffer";
    frame = esp_cam_ctlr_alloc_buffer(csi, FRAME_SIZE, MALLOC_CAP_SPIRAM | MALLOC_CAP_DMA);
    result = ESP_ERR_NO_MEM;
    if (!frame) {
        goto finish;
    }

    // Mark the two halves distinctly so that an undelivered DMA buffer also
    // fails the bar check rather than looking like flat valid camera data.
    memset(frame, 0x35, FRAME_SIZE / 2);
    memset(frame + FRAME_SIZE / 2, 0xbc, FRAME_SIZE / 2);
    STEP("DMA initialization", esp_cache_msync(frame, FRAME_SIZE, ESP_CACHE_MSYNC_FLAG_DIR_C2M));
    const esp_cam_ctlr_evt_cbs_t callbacks = {.on_trans_finished = frame_finished, .on_error = record_error};
    STEP("CSI callbacks", esp_cam_ctlr_register_event_callbacks(csi, &callbacks, &state));
    STEP("CSI enable", esp_cam_ctlr_enable(csi));
    enabled = true;
    started = true;
    STEP("CSI start", esp_cam_ctlr_start(csi));
    int stream = 1;
    stream_attempted = true;
    STEP("sensor stream on", esp_cam_sensor_ioctl(sensor, ESP_CAM_SENSOR_IOC_S_STREAM, &stream));
    vTaskDelay(pdMS_TO_TICKS(250));
    esp_cam_ctlr_trans_t transfer = {.buffer = frame, .buflen = FRAME_SIZE};
    STEP("queue one frame", esp_cam_ctlr_receive(csi, &transfer, 100));
    stage = "complete raw frame";
    result = ESP_ERR_TIMEOUT;
    if (xSemaphoreTake(state.finished, pdMS_TO_TICKS(1200)) == pdTRUE) {
        result = state.dma_bytes == FRAME_SIZE ? ESP_OK : ESP_ERR_INVALID_SIZE;
    }
    #undef STEP

finish:
    if (result != ESP_OK) {
        printf("Capture %s: %s\n", stage, esp_err_to_name(result));
    }
    bool csi_deleted = csi == NULL;
    if (started) {
        note_cleanup(&result, esp_cam_ctlr_stop(csi), "CSI stop");
    }
    if (stream_attempted) {
        int stream_stop = 0;
        note_cleanup(&result, esp_cam_sensor_ioctl(sensor, ESP_CAM_SENSOR_IOC_S_STREAM, &stream_stop), "stream off");
    }
    note_cleanup(&result, gpio_set_level(camera_power, 0), "camera supply off");
    if (enabled) {
        note_cleanup(&result, esp_cam_ctlr_disable(csi), "CSI disable");
    }
    if (csi) {
        esp_err_t deleted = esp_cam_ctlr_del(csi);
        note_cleanup(&result, deleted, "CSI release");
        csi_deleted = deleted == ESP_OK;
    }
    if (sensor) {
        note_cleanup(&result, esp_cam_sensor_del_dev(sensor), "sensor release");
    }
    if (sccb) {
        note_cleanup(&result, esp_sccb_del_i2c_io(sccb), "SCCB device release");
    }
    if (bus) {
        note_cleanup(&result, i2c_del_master_bus(bus), "SCCB bus release");
    }
    if (ldo && csi_deleted) {
        note_cleanup(&result, esp_ldo_release_channel(ldo), "PHY supply release");
    }
    printf("CSI DMA bytes=%u, transport flags=0x%02lx\n", (unsigned)state.dma_bytes, (unsigned long)state.errors);
    if (result == ESP_OK) {
        result = esp_cache_msync(frame, FRAME_SIZE, ESP_CACHE_MSYNC_FLAG_DIR_M2C);
        if (result == ESP_OK) result = verify_frame(frame, pattern);
        if (result == ESP_OK && state.errors != 0) {
            result = ESP_ERR_INVALID_RESPONSE;
        }
        if (result == ESP_OK) send_thumbnail(frame);
    }
    if (csi_deleted) {
        heap_caps_free(frame);
        if (state.finished) {
            vSemaphoreDelete(state.finished);
        }
    }
    return result;
}

static bool prepared;
static bool attempted;

esp_err_t popcalc_csi_prepare(void)
{
    if (attempted) return ESP_ERR_INVALID_STATE;
    if (gpio_set_level(camera_power, 0) != ESP_OK ||
        gpio_set_direction(camera_power, GPIO_MODE_OUTPUT) != ESP_OK ||
        gpio_set_level(camera_power, 0) != ESP_OK) {
        return ESP_ERR_INVALID_STATE;
    }
    prepared = true;
    return ESP_OK;
}

esp_err_t popcalc_csi_capture_once(int clock_mhz, bool pattern)
{
    if (!prepared || attempted) return ESP_ERR_INVALID_STATE;
    if (clock_mhz != 24 && clock_mhz != 25) return ESP_ERR_INVALID_ARG;
    // The static DMA/ISR state stays valid on partial driver cleanup failure.
    // Never retry until the board is reset and the fault inspected.
    attempted = true;
    return take_frame(clock_mhz, pattern);
}

#ifndef POPCALC_CSI_EMBEDDED
static bool parse_command(const char *input, int *clock_mhz, bool *pattern)
{
    const char *clock = NULL;
    if (strncmp(input, "capture bars ", sizeof("capture bars ") - 1) == 0) {
        *pattern = true;
        clock = input + sizeof("capture bars ") - 1;
    } else if (strncmp(input, "capture scene ", sizeof("capture scene ") - 1) == 0) {
        *pattern = false;
        clock = input + sizeof("capture scene ") - 1;
    }
    if (clock && strcmp(clock, "verified-24mhz") == 0) {
        *clock_mhz = 24;
        return true;
    }
    if (clock && strcmp(clock, "verified-25mhz") == 0) {
        *clock_mhz = 25;
        return true;
    }
    return false;
}

void app_main(void)
{
    if (popcalc_csi_prepare() != ESP_OK) {
        puts("Camera supply could not be held off. Stop bench test.");
        return;
    }
    puts("pop!calc stationary CSI diagnostic. Camera remains off until you enter a capture command.");
    puts("Disconnect the motor. Verify the pin map and rails before using capture bars verified-24mhz or capture bars verified-25mhz.");
    puts("Use capture scene with the measured clock to obtain a live preview after a successful bar test.");
    char input[48];
    size_t length = 0;
    bool overflow = false;
    while (true) {
        int next = getchar();
        if (next == EOF) {
            clearerr(stdin);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        if (next != '\r' && next != '\n') {
            if (next < 32 || next > 126 || length >= sizeof input - 1) {
                overflow = true;
            } else {
                input[length++] = (char)next;
            }
            continue;
        }
        if (length == 0 && !overflow) {
            continue;
        }
        input[length] = '\0';
        int clock_mhz = 0;
        bool pattern = false;
        if (!overflow && parse_command(input, &clock_mhz, &pattern)) {
            esp_err_t result = popcalc_csi_capture_once(clock_mhz, pattern);
            printf("CSI result: %s. Reset the diagnostic to make another capture.\n", esp_err_to_name(result));
            return;
        }
        puts("Unknown command. Camera supply remains off.");
        length = 0;
        overflow = false;
    }
}
#endif
