idf_component_register(SRCS "main.cpp" INCLUDE_DIRS "." REQUIRES esp_driver_spi esp_driver_gpio spi_flash efuse esp_hw_support esp_system esp_timer)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
