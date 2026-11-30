# Calculator firmware for a home build

The local preview runs the C++ calculator, graphs, history and on-screen keypad. The ESP32-P4 diagnostic image tests boot and calculation over USB. The separate [Focus bring-up profile](display-driver-status.md) drives the physical LCD in measured stages and can enable the verified key matrix. Camera motion, charging and radio stay gated.

## Try the calculator before ordering hardware

From the repository root on Windows, with Python installed:

```powershell
python firmware/tools/bootstrap_tools.py zig
python firmware/tools/build_host.py
python firmware/tools/preview.py --resolution 854x480
```

Open [the local preview](http://127.0.0.1:8765). The landscape raster matches the Focus panel's pixel count. Try `sin(pi/2)+2^3` for a result of 9, or graph `sin(x)`. Click the circular keys to try the physical layout. Press Ctrl+C in the terminal to end the preview. [Build and preview details](build.md)

## Build a USB diagnostic image

Follow the [workspace ESP-IDF setup](build.md). Identify the Waveshare module's actual P4 silicon and flash first. The checked rev3 diagnostic image's header accepts v3.1–v3.99. ESP-IDF's separate legacy build targets 0.x/1.x. Both profiles use 16 MB flash. Read the actual image's supported range before writing it, especially for v3.0.

```powershell
# Example for confirmed rev3-class silicon
python firmware/tools/build_idf.py rev3 --diagnostics
```

The build produces the ESP-IDF flash manifest, bootloader, partition table and app in `firmware/build-rev3-diagnostics/`. For earlier silicon use `legacy` and its separate build directory. The tool records the binary hash under `firmware/validation/`. It does not connect to a device.

### First article on the bench

1. Follow the [board power checks](../../hardware/docs/power-qualification.md). Leave JP1 open and the display, camera, speaker and battery disconnected for the first boot. Use the qualified USB or bench power arrangement with the correct single source selection before running a serial tool.
2. Connect a known data-capable USB cable to J1. Use the ESP32-P4 USB Serial/JTAG COM port. SW51 is P4 BOOT and SW50 is P4 RESET. If normal detection fails on a qualified board, hold SW51, briefly press and release SW50, then release SW51. Verify that the port reports ESP32-P4 with the expected silicon revision and flash before writing. [Service switch assignments](../../docs/manual-layout-handoff.md) · [Espressif USB Serial/JTAG connection](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-guides/usb-serial-jtag-console.html)
3. On a new unit with v3.1–v3.99 silicon and 16 MB flash, run the [headless commissioning procedure](connectivity-exam.md#first-boot-on-a-new-board) before loading the normal application. Once the profile and power are verified, use that build's generated `flash_args` with the actual COM port. Keep the serial terminal closed during the write. [ESP-IDF flashing instructions](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/get-started/start-project.html#flash-onto-the-device)
4. Open a serial terminal with a newline after each command. Use `help`, `calc 2+3*4` (expect `result=14`), `result` and `diag`. This verifies boot and the calculator path over USB without a panel.
5. Use `matrix` to read the 49 raw switch states in SW1–SW49 order after a separate qualified matrix build. The default diagnostics image reports `matrix=BLOCKED`. `tap 1` exercises a simulated key on either diagnostic profile. It does not confirm that SW1 is wired or actuating properly.

Physical matrix scanning is controlled by `CONFIG_POPCALC_MATRIX_QUALIFIED`. Keep speaker diagnostics separate until the speaker and GPIO domain are verified. See [display qualification steps](display-driver-status.md) for the Focus panel.

For steps 2 and 3, this example uses the workspace Python from the repository root and then the build directory for the relative paths in `flash_args`. Substitute your board's COM port and selected profile:

```powershell
$espPython = (Resolve-Path '.tools/idf-tools/python_env/idf6.1_py3.13_env/Scripts/python.exe').Path
$calcPort = 'COM7'
& $espPython -m esptool --chip esp32p4 --port $calcPort flash-id
& $espPython -m esptool --chip esp32p4 image-info firmware/build-rev3-diagnostics/popcalc.bin
```

After the revision shown by the tool matches the selected profile and the reported capacity is 16 MB:

```powershell
Push-Location firmware/build-rev3-diagnostics
try {
    & $espPython -m esptool --chip esp32p4 --port $calcPort write-flash '@flash_args'
} finally {
    Pop-Location
}
```
