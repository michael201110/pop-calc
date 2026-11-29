idf_component_register(SRCS "photos.cpp" "photo_files.cpp" "jpeg_preview.cpp"
                       "littlefs_core.c" "nor_photos.cpp" "esp_photo_nor.cpp"
                       INCLUDE_DIRS "include" REQUIRES board spi_flash heap)
