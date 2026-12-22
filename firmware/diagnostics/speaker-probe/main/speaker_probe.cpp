#include "speaker_test.hpp"

#include <cstdio>
#include <cstring>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

extern "C" void app_main() {
    const esp_err_t mute = initialize_speaker_mute();
    if (mute != ESP_OK) {
        std::printf("Amplifier mute initialization failed (%s)\n", esp_err_to_name(mute));
        return;
    }

    constexpr char command[] = "speaker test";
    std::puts("pop!calc speaker probe. After verifying J64 and the supply, enter speaker test.");
    char input[sizeof(command) - 1]{};
    std::size_t size = 0;
    bool overflow = false;
    while (true) {
        const int character = std::getchar();
        if (character == EOF) {
            std::clearerr(stdin);
            vTaskDelay(pdMS_TO_TICKS(20));
            continue;
        }

        if (character != '\r' && character != '\n') {
            if (size < sizeof(input))
                input[size++] = static_cast<char>(character);
            else
                overflow = true;
            continue;
        }
        if (size == 0)
            continue;
        if (!overflow && size == sizeof(input) && std::memcmp(input, command, sizeof(input)) == 0)
            break;
        std::puts("Enter speaker test to play one tone.");
        size = 0;
        overflow = false;
    }

    const esp_err_t result = play_speaker_test();
    std::printf("Speaker test finished (%s)\n", esp_err_to_name(result));
    std::puts("Check amplifier shutdown at GPIO42. Reset to run another tone.");
}
