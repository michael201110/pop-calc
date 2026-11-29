# Stationary Waveshare 20869 probe

This ESP32-P4 diagnostic checks the camera during first-article work. It keeps the camera supply off until the operator enters the exact command **probe** over USB Serial/JTAG. It enables the existing camera rail briefly, reads the OV5647 chip ID at its 7-bit SCCB address, and turns the camera back off. A matching sensor returns **0x5647**. This test exercises power, enable and control continuity before MIPI capture work.

Verify the module revision, unpowered flex pin map, connector latch, board rail and bench setup first. Disconnect the pop-up motor and leave the panel and battery off this test fixture. Use the output files for the actual P4 silicon revision. Keep this diagnostic separate from examination operation. [Board and camera qualification](../../../hardware/validation/stock-camera/README.md) · [Espressif OV5647 driver](https://github.com/espressif/esp-video-components/tree/master/esp_cam_sensor/sensors/ov5647)

With the motor physically disconnected, **limits** reads the existing active-low Hall inputs on GPIO51 and GPIO52 without driving the motor. Test each mechanical endpoint by hand before the one-shot sensor probe.

The board uses GPIO31 for CAM_PWR_EN and GPIO10/11 for control SDA/SCL through U8. This is a stationary identity test. Image capture, CSI signal quality, end-stop response, and cable lifetime are separate measurements.

The standalone image built with ESP-IDF 6.1 for ESP32-P4 v3.1–v3.99 and 16 MB flash. Match the installed silicon revision before writing. The archive includes the app, bootloader, partition table and flash manifest. Physical I²C, Hall and CSI checks remain first-article work. [Rev3-class image](../../validation/target-images/popcalc-rev3-camera-probe.zip) · [Binary verification](../../validation/camera-probe-rev3.json)

To build for a different silicon family, set the actual revision in **Component config → Hardware Settings → Chip revision** in an activated ESP-IDF 6.1 shell. Build from this directory.

```powershell
idf.py -D IDF_TARGET=esp32p4 -B build-camera-probe build
```
