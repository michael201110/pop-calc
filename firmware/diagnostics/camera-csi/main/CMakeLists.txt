idf_component_register(SRCS "camera_csi.c"
                       PRIV_REQUIRES esp_driver_cam esp_driver_gpio esp_driver_i2c esp_hw_support)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
