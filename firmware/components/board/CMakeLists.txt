idf_component_register(SRCS "board.cpp" "matrix_scan.cpp" INCLUDE_DIRS "include" REQUIRES esp_driver_gpio esp_hw_support esp_rom)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
