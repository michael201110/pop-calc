# First-unit bench sequence (Rev2 Direct)

Use the [current motherboard and prototype gates](../../BOM.md#before-ordering-and-powering), not a legacy adapter board. These are engineering builds, not a certification that target peripherals have been measured. Select the ESP32-P4 image using the actual module silicon and 16 MB flash configuration. Do not erase a board with an existing exam/mode record.

## 1. Power and normal-mode commissioning

- With all sources detached, inspect the delivered board and rails for shorts, the fitted parts, the populated J60 latch and contacts, J1 shell stakes, motor lands, J2 polarity and CE hard strap and JP3. Use a current-limited bench fixture. No battery during first power-up. JP3 must select exactly one source. A direct 3.3 V J3 fixture (pins 2–3 of JP3) must not be tied to the regulator output or an unverified USB VBUS supply; verify polarity, isolation and expected rail levels before connecting a USB host. For SYS_RAW-powered loads, separately validate the regulator/isolated source path; direct J3 power does not necessarily energize the speaker, motor regulator or LCD backlight converter.
- On the exact, previously unused Rev3 board, follow [first-unit commissioning](connectivity-exam.md#first-boot-on-a-new-board). Preserve NVS when installing the selected diagnostic image after readback. If the module is not the expected silicon or the NVS is not virgin, diagnose rather than erase a lock record.
- Check rails, current and headless calculations. Use `diag`, `calc`, `result` and `tap` in the serial profile; simulated taps do not prove the matrix.

## 2. Real display and keypad

Build the [Focus bench profile](display-driver-status.md) from the pinned vendor example; enable physical matrix input only after verifying all 49 switch/diode paths and voltages. Measure the panel logic rails, DSI pattern output, installed orientation and backlight current. Confirm the side-button plunger and all keys. Build the separate console-free image from **measured** rotation and duty, then verify repeated startup, wake and power cycles.

## 3. Supervised real peripheral bench image

Build-only, never flashes:

```powershell
python firmware/tools/build_idf.py rev3 --peripheral-bench
```

The main calculator application now includes a separate opt-in motor/Hall backend, ADC readout and speaker test. This is not a closed-case or exam deployment image. It needs a normal-mode commissioned unit. Verify supply/current limit, observed actuator limits, open supervised fixture and measured direction first; keep a physical power disconnect accessible. GPIO26/27 drive DRV8837 IN1/IN2; GPIO51/52 read deployed/retracted Hall outputs active-low. MP1/MP2 are the actual motor outputs. The board has no readable motor-current, obstruction, driver-fault or motor-rail feedback; verify the motor, MCP1700 regulator and protections physically.

| Command | Function |
|---|---|
| `motor status` | Hall raw levels and command-level drive/state readings; begin with motor disconnected |
| `motor stop` | Disarm and request both controls low |
| `motor arm verified in1-extends MS` or `motor arm verified in2-extends MS` | Arm one supervised operation with actual measured direction and independently established safe time limit (supported 50–2500 ms, not a recommended or guessed time) |
| `camera extend` / `camera retract` | Runtime motion state machine; one operation per arm. A separate 5 ms software timer also cuts controls on target Hall, conflicting limits, stale application service or time limit. Not an independent hardware safety interlock. |
| `power sense verified` | GPIO49 ADC2 channel 0 calibrated ADC input mV and nominal 2× divider voltage estimate; compare with TP11. No battery-percent fiction or charging writes. |
| `speaker test` | Low-volume I²S diagnostic tone with verified speaker, rails and voltage domains |

Exam restriction, shutdown and wrong app state inhibit motion; no default build starts motion. Inspect any fault instead of increasing the timeout.

## 4. Stationary camera capture in the diagnostic application

The ordinary camera probe remains the preferred sensor-ID test. The integrated headless Rev3 bench profile reuses the OV5647/SCCB/CSI RAW8 code from [camera-csi](../diagnostics/camera-csi/README.md). The helper verifies the exact packages and every manifest-listed file from the existing pinned dependency lock. Fetch the diagnostic's managed components through its documented SDK setup, or use the existing locally verified cache.

```powershell
python firmware/tools/build_idf.py rev3 --peripheral-bench --stationary-csi-components path/to/managed_components
```

Verify actual stock module, control bus, flex mapping, rails and measured sensor clock. Motor **physically disconnected**, display DSI disabled. Use `stationary capture bars verified-24mhz` or `stationary capture bars verified-25mhz`, then restart and run `stationary capture scene` with the same measured clock suffix. The code verifies DMA size and transport/preview conditions before printing a checksummed grayscale thumbnail. Extract PGM with `diagnostics/camera-csi/extract_preview.py`. Capture is one shot per boot, including failure. Motor re-arm is blocked after a capture attempt. This is not yet a simultaneous DSI/CSI photo/gallery backend or proof of live capture during motion.

## 5. Portable assembly and exam witness

Confirm [pack, harness and charging restrictions](../../BOM.md#yet-to-choose-or-qualify). Hand-cycle a fully dry-fitted mechanism, then qualify actual current, stops, strain relief and live capture while moving. After display/keypad qualification confirm [D50 software witness and lock behavior](connectivity-exam.md) including visibility in the case. The LED does not establish official exam approval.
