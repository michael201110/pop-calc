# Focus display integration

The current print design uses the two-lane Focus E30RA-I-MS550-N with an ST7701S controller. The native scan is 480 × 854. The opt-in ESP32-P4 bench driver takes the 854 × 480 calculator framebuffer and rotates it into two RGB888 DMA buffers. The default target remains headless. Run the [host preview](home-bring-up.md) to inspect the calculator in landscape. [Panel specification](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)

## Verify the vendor initialization

Save the [Focus E30RA-I-MS550-N example](https://focuslcds.com/wp-content/uploads/Code/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt) locally and run:

```powershell
python firmware/tools/check_focus_panel.py path/to/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt
python firmware/tools/build_idf.py rev3 --focus-vendor path/to/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt
```

The offline check pins the exact vendor file and verifies reset timing, register framing, terminal display commands and the declared timing. The build creates the table under `build-rev3-focus/focus/` from your local copy and fingerprints it with the firmware sources. Choose `legacy` only after confirming the actual silicon. The Focus build enables the module's HEX PSRAM at 80 MHz and checks the available external memory before it drives the panel. Focus limits use of the example and its derivatives to Focus products.

The example requests a 31 MHz pixel clock, yielding 60.111 Hz with its 544 × 948 total raster. ESP-IDF 6.1 rounds the divider from the default 240 MHz source to 8, yielding an expected 30 MHz and **58.172 Hz** on the target with the same blanking. The configured 500 Mbit/s per lane leaves room for protocol overhead above the expected 360 Mbit/s RGB888 payload per lane. Measure the achieved refresh, lane rate and stable scanout on the first article before accepting that timing. [ESP32-P4 clock sources](https://github.com/espressif/esp-idf/blob/release/v6.1/components/soc/esp32p4/include/soc/clk_tree_defs.h) · [ESP-IDF divider](https://github.com/espressif/esp-idf/blob/release/v6.1/components/esp_hal_lcd/mipi_dsi_hal.c)

## First panel bring-up

1. Match the display interconnect to the sole Rev2 Direct PCB and check continuity, contact-face orientation and DSI polarity at J61. The board carries panel IOVCC and reset conditioning; do not use an older adapter layout. Confirm the module revision, GPIO47 and its LDO4 voltage domain, source selection and current-limited bench setup. Keep the battery disconnected, charging inhibited, and backlight disabled. See the [current hardware procedure](home-bring-up.md).
2. `display rails verified` enables the display load switch and holds reset and backlight low. Measure the board's nominal 3.0 V VCI and 1.8 V IOVCC at the connector with an approved fixture. Confirm reset levels and the power-off state before continuing. The TPS22919 requires a 1.0 V minimum high at its ON pin. Check GPIO47 high and low at the actual switch, including the module's 1.8 V domain and reset behavior. [Load switch datasheet](https://www.ti.com/lit/ds/symlink/tps22919.pdf)
3. `display start verified dcs clockwise` starts the controller and portrait DPI scan. Use `counterclockwise` in place of `clockwise` for the other panel orientation. The Waveshare module schematic connects the D-PHY supply to LDO3. The driver configures that supply for 2.5 V and leaves LDO4 under the module's existing configuration. ESP-IDF 6.1 transmits DCS packets through its DBI helper. The Focus example's generic helper names leave that packet choice unspecified, so confirm successful initialization on the physical panel. Module schematic · [ESP32-P4 DSI API](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/lcd/dsi_lcd.html)
4. Confirm video timing, LED polarity and the backlight current limit on the fixture. `display backlight verified 5` enables the 20 kHz PWM at 5% duty for initial observation after DPI has submitted a frame and reported frame completions. The diagnostic duty range is 5–20%. `display dark` blanks the backlight immediately. Check `pattern 0` through `pattern 7` for RGB order, geometry, text and glyphs, then `pattern off` returns to the calculator. [Backlight driver datasheet](https://www.ti.com/lit/ds/symlink/tps61169.pdf)
5. `display stop` blanks the backlight, asserts panel reset, stops scanout and holds reset low for at least 120 ms before turning off the logic supplies. `display status` reports the firmware's requested state. Run the on-screen calculation and inspect timing and operating temperature before treating the display path as qualified. [ST7701S power sequencing, section 9](https://focuslcds.com/wp-content/uploads/Drivers/ST7701S.pdf#page=162)

## Physical keypad and console-free use

After comparing the assembled matrix against the board pin map and confirming its pullups and drive levels, build the staged Focus image with physical keys. This produces `build-rev3-focus-matrix`, leaving the ordinary Focus and USB diagnostics profiles separate. At the bench, use `matrix` to identify every switch and then use the physical keys to enter calculations while the Focus backend is running.

```powershell
python firmware/tools/build_idf.py rev3 --focus-vendor path/to/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt --verified-matrix
```

Use `side` to read SW54. Check high when released and low when pressed with the installed pill plunger. GPIO36 is read as an input with the board's bias network. Keep the button released when entering joint download mode. In the console-free build, one press blanks the screen and the next restores a confirmed frame at the measured duty. Matrix input waits for all keys to be released after wake. Panel logic, the calculator and D50 remain active through blanking.

After measuring successful physical boot and choosing the installed scan rotation and backlight duty, build the separate console-free auto-start image. The recorded orientation and duty must match the bench result. In this example, the operator has verified clockwise scan and 10% duty. Add `--verified-exam-witness` only after separately qualifying the fitted D50, radio-reset path and visibility per the exam witness guide.

```powershell
python firmware/tools/build_idf.py rev3 --focus-vendor path/to/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt --verified-matrix --qualified-focus clockwise --qualified-brightness 10
```

The qualified build renders the first calculator frame before illuminating the panel. Startup failures leave the backlight dark. Verify POR, key input, display wake, and repeated power cycles on the exact assembled unit. The image still needs those physical pass records before a calculator release.

## Portable transport already tested

`pc/transport.hpp` and `transport.cpp` define dimensions, RGB565 format, owned staging, validated region updates, synchronous transfer completion and errors. The Focus backend separately owns its two ESP-IDF DMA buffers, presents complete rotated frames, and waits for two fresh frame-completion callbacks before reusing a previously submitted buffer. A timeout switches off the backlight. The drawing source remains owned by the calculator runtime.

Runtime retains one application framebuffer and keeps dirty-region rendering for the UI. The Focus scanout submits a complete frame so both DMA buffers retain coherent pixels. Measure scanout, UI latency and memory with the physical device before tuning.

Mock tests cover the portable renderer and transport. The normal diagnostic build exercises patterns in RAM. After explicit Focus setup, the same patterns submit to the hardware backend. On Focus, `display sleep` only blanks the backlight. `display wake` prepares video for another explicit backlight command. The separate `brightness N` command remains a simulation. The physical LCD, cable and power sequencing still need a bench result.

### Side-button power controls

On the browser preview and the display-qualified build, tap to enter Display Sleep or return to Active. Hold for about 0.65 seconds to open Power; tap to cycle and hold again to select. Cancel is selected first. Tap to wake from Idle or Shut Down too. During exam restriction the menu is blocked; display sleep/wake remains available.

Display Sleep fades to black before blanking the backlight; wake fades back to the same page. Waking from Shut Down instead plays the CAD wordmark and opens the Home app grid. Idle also suspends keypad scanning and cancels background calculations/graphs. Shut Down saves the session when allowed and switches off the LCD logic supplies after storage finishes. This is software standby: the processor remains powered so it can watch the side switch. Verify panel reinitialization, retained work and current draw on the assembled board before relying on the power states.
