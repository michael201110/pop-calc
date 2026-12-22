#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

enum {
    CAMERA_ADDRESS = 0x36,
    CHIP_ID_REGISTER = 0x300a,
    OV5647_CHIP_ID = 0x5647,
    TRANSACTION_TIMEOUT_MS = 100,
};

static const gpio_num_t camera_power = GPIO_NUM_31;
static const gpio_num_t control_sda = GPIO_NUM_10;
static const gpio_num_t control_scl = GPIO_NUM_11;
static const gpio_num_t deployed_limit = GPIO_NUM_51;
static const gpio_num_t retracted_limit = GPIO_NUM_52;

static void read_limits(void)
{
    const gpio_config_t inputs = {
        .pin_bit_mask = (1ULL << deployed_limit) | (1ULL << retracted_limit),
        .mode = GPIO_MODE_INPUT,
    };
    if (gpio_config(&inputs) != ESP_OK) {
        puts("Hall input setup failed");
        return;
    }
    const int deployed_n = gpio_get_level(deployed_limit);
    const int retracted_n = gpio_get_level(retracted_limit);
    printf("Hall raw active-low: deploy=%d retract=%d%s\n", deployed_n, retracted_n,
           deployed_n == 0 && retracted_n == 0 ? " (conflicting endpoints)" : "");
}

static esp_err_t read_register(i2c_master_dev_handle_t device, uint16_t address, uint8_t *value)
{
    const uint8_t command[] = {address >> 8, address & 0xff};
    return i2c_master_transmit_receive(
        device, command, sizeof(command), value, 1, TRANSACTION_TIMEOUT_MS);
}

static esp_err_t read_chip_id(i2c_master_dev_handle_t device, uint16_t *chip_id)
{
    uint8_t high = 0;
    uint8_t low = 0;
    esp_err_t result = read_register(device, CHIP_ID_REGISTER, &high);
    if (result == ESP_OK) {
        result = read_register(device, CHIP_ID_REGISTER + 1, &low);
    }
    if (result == ESP_OK) {
        *chip_id = ((uint16_t)high << 8) | low;
    }
    return result;
}

static esp_err_t probe(uint16_t *chip_id)
{
    i2c_master_bus_handle_t bus = NULL;
    i2c_master_dev_handle_t device = NULL;
    const i2c_master_bus_config_t bus_config = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = control_sda,
        .scl_io_num = control_scl,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
    };
    const i2c_device_config_t device_config = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = CAMERA_ADDRESS,
        .scl_speed_hz = 100000,
    };
    esp_err_t result = i2c_new_master_bus(&bus_config, &bus);
    if (result == ESP_OK) {
        result = i2c_master_bus_add_device(bus, &device_config, &device);
    }
    if (result == ESP_OK) {
        result = gpio_set_level(camera_power, 1);
    }
    if (result == ESP_OK) {
        // Let the board's hardware CAM_ENABLE RC and camera supply settle.
        vTaskDelay(pdMS_TO_TICKS(120));
        result = read_chip_id(device, chip_id);
    }
    const esp_err_t power_off = gpio_set_level(camera_power, 0);
    if (device) {
        i2c_master_bus_rm_device(device);
    }
    if (bus) {
        i2c_del_master_bus(bus);
    }
    return power_off != ESP_OK ? power_off : result;
}

void app_main(void)
{
    const esp_err_t level = gpio_set_level(camera_power, 0);
    const esp_err_t direction = gpio_set_direction(camera_power, GPIO_MODE_OUTPUT);
    if (level != ESP_OK || direction != ESP_OK || gpio_set_level(camera_power, 0) != ESP_OK) {
        puts("camera power could not be initialized; stop bench test");
        return;
    }
    puts("pop!calc 20869 stationary camera probe");
    puts("Camera power is off. With the motor disconnected, use limits or verify the flex and enter probe.");
    char input[16];
    size_t used = 0;
    bool too_long = false;
    while (true) {
        const int character = getchar();
        if (character == EOF) {
            clearerr(stdin);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }
        if (character != '\r' && character != '\n') {
            if (used < sizeof(input) - 1) {
                input[used++] = (char)character;
            } else {
                too_long = true;
            }
            continue;
        }
        if (used == 0 && !too_long) {
            continue;
        }
        input[used] = '\0';
        if (!too_long && used == sizeof("limits") - 1 && strcmp(input, "limits") == 0) {
            read_limits();
            used = 0;
            continue;
        }
        if (too_long || used != sizeof("probe") - 1 || strcmp(input, "probe") != 0) {
            used = 0;
            too_long = false;
            puts("Use probe for the sensor ID or limits for the Hall inputs.");
            continue;
        }
        uint16_t chip_id = 0;
        esp_err_t result = probe(&chip_id);
        if (result != ESP_OK) {
            printf("camera probe failed: %s\n", esp_err_to_name(result));
            return;
        }
        printf("sensor id=0x%04x (%s); camera supply switched off\n",
               (unsigned)chip_id, chip_id == OV5647_CHIP_ID ? "OV5647" : "unexpected sensor");
        return;
    }
}
