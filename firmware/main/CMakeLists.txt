set(main_sources "main.cpp")
set(main_dependencies board calculator input display power storage connectivity camera ui nvs_flash esp_timer esp_psram)
if(CONFIG_POPCALC_SPEAKER_DIAGNOSTIC)
    list(APPEND main_sources "speaker_test.cpp")
endif()
# ESP-IDF resolves component dependencies before SDK configuration. The
# physical driver source is still compiled only for a Focus profile.
set(private_dependencies esp_driver_gpio esp_driver_i2s esp_driver_ledc esp_hw_support esp_lcd)
if(CONFIG_POPCALC_FOCUS_DRIVER)
    list(APPEND main_sources "focus_p4.cpp")
    if(NOT EXISTS "${CMAKE_BINARY_DIR}/focus/popcalc_focus_init.hpp")
        message(FATAL_ERROR "Generate the checked Focus init table using tools/build_idf.py --focus-vendor PATH")
    endif()
    set(focus_include "${CMAKE_BINARY_DIR}/focus")
endif()
idf_component_register(SRCS ${main_sources} INCLUDE_DIRS "." REQUIRES ${main_dependencies}
                       PRIV_INCLUDE_DIRS ${focus_include} PRIV_REQUIRES ${private_dependencies})

target_compile_options(${COMPONENT_LIB} PRIVATE -fstack-usage)
