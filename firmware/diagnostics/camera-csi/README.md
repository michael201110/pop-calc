# Stationary camera CSI diagnostic

This separate ESP32-P4 bench image initializes the stock Waveshare 20869 OV5647, captures one 800 × 640 RAW8 frame in PSRAM, and powers down the camera before printing a small grayscale preview over USB Serial/JTAG. First capture the sensor's internal color bars to check the CSI link, then capture a live scene to check orientation and lens function. The app leaves the motor, panel and storage alone.

The workstation build targets ESP32-P4 v3.1–v3.99 and 16 MB flash. [Rev3 image and preview extractor](../../validation/target-images/popcalc-rev3-camera-csi.zip) · [Build evidence](../../validation/camera-csi-rev3.json)

## Bench sequence

1. Follow the [stock camera fit and electrical checks](../../../hardware/validation/stock-camera/README.md). Use an open bench fixture with the motor physically disconnected and the charger isolated. Verify the stock tail seating and supply pins, continuity of both CSI lanes and the clock pair, and the module's actual onboard sensor clock. The test starts with a known sensor identity and working control bus. [Stationary ID and Hall probe](../camera-probe/README.md)
2. Build the stand-alone project with ESP-IDF 6.1 and Component Manager enabled. The defaults select an ESP32-P4 Rev3-class chip, 16 MB flash and 32 MB-capable HEX PSRAM. Use the generated flash files only for the measured P4 silicon. The project requests Espressif's pinned OV5647 component. [Espressif sensor registry](https://components.espressif.com/components/espressif/esp_cam_sensor/versions/2.7.0)
3. With the clock measured and the rail verified, enter the matching exact command over USB Serial/JTAG. The commands are `capture bars verified-24mhz` or `capture bars verified-25mhz`. The receiver estimates 400 or 417 Mbit/s per lane from the same sensor register profile. The 24 MHz setting follows Espressif's format. The 25 MHz setting is a first-article trial based on proportionally scaling that receiver rate. Verify the actual lane behavior on the fitted module. [Espressif 800 × 640 sensor profile](https://github.com/espressif/esp-video-components/blob/master/esp_cam_sensor/sensors/ov5647/ov5647.c) · [Raspberry Pi OV5647 clock reference](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/ov5647-overlay.dts)
4. Look for `CSI result: ESP_OK`, `CSI DMA bytes=512000`, zero transport flags, and visible bands in the preview. A clipped, shifted or unstable preview needs a wiring and receiver review even if those counters pass. If the PHY has no clock or packets, verify the measured clock, sensor supply and connector polarity before another attempt. Reset the diagnostic and repeat with `capture scene verified-24mhz` or `capture scene verified-25mhz` to view a stationary live image.

The full raw frame stays in RAM. The console thumbnail is a checksummed 100 × 80 grayscale preview produced by averaging the Bayer samples in each 8 × 8 block. Save the local monitor log and extract it with Python. This standard portable graymap opens in image software such as ImageMagick and GIMP.

```powershell
python extract_preview.py camera-monitor.log camera-preview.pgm
```

Build from this directory in an activated ESP-IDF shell.

```powershell
idf.py -D IDF_TARGET=esp32p4 -B build-camera-csi build
```

Validate this image on the physical board before designing around the assumed sensor timing. Integrated photo capture, optics, motor sequencing, and camera performance through the complete installed flex remain system acceptance checks.
