idf_component_register(
    SRCS "speaker_probe.cpp" "../../../main/speaker_test.cpp"
    PRIV_INCLUDE_DIRS "../../../main"
    PRIV_REQUIRES esp_driver_gpio esp_driver_i2s
)
