# pop!calc Rev1 whole-board audit
25 November 2026

The active first-article revision includes the Focus display and Seltech speaker. This audit used the active KiCad sources, native netlists, measured PCB geometry and assembly files. The [fabrication release](RELEASE.md) contains the revised manufacturing data.

## Changes applied

| Area | Finding and correction |
|---|---|
| Camera endpoints | The 3.3 V pull-up on GPIO48 could overdrive its default 1.8 V bank. U13 now connects directly to GPIO51, module pad 79, for deploy. U12 connects to GPIO52, module pad 80, for retract. Both signals are active low. These pads are on the same 3.3 V supply as the Hall devices. D52, D53, R96 and the long wraparound routes were removed. GPIO48 is open. |
| Display return paths | Added six tented ground vias where the main DSI pairs change layers. The maximum distance from a DSI signal via to a ground via went from 6.455 mm to 1.866 mm. |
| Ground connection | Centered the existing bottom GND trace on its via at X 62.904364 mm, Y 83.968293 mm. Enabled the via-centering check in the live project. |
| Assembly alignment | Added three 1.00 mm exposed copper fiducials on the back with 2.00 mm mask openings for the back-side J2 assembly. |
| Part selection | SW53 uses the specified C&K gold-contact JS102011SABN for the low-current enable input. U401 uses the specified Winbond W25Q512JVEIM. The previous Q suffix fixes the QE bit high and changes the pin/reset behavior. C58 now uses Murata GRM188Z71A475KE15D, 4.7 µF 10 V X7R, preserving the specified dielectric and land pattern. |

Sources for the endpoint supply are the [Waveshare module pin table](https://docs.waveshare.net/ESP32-P4-Module/), the [module schematic](../../datasheets/module-schematic-v1.1.pdf), section 2.3 of the [Espressif P4 pinout](https://documentation.espressif.com/esp32-p4_datasheet_en.html) and the [TI Hall switch datasheet](https://www.ti.com/lit/ds/symlink/tmag5231.pdf). Part details are documented in the [C&K JS series drawing](https://www.ckswitches.com/media/1434/slides.pdf), the [Winbond ordering table](https://datasheet.lcsc.com/datasheet/pdf/df16db17773162047ff942120abfb40b.pdf?productCode=C2962011) and the [Murata component model](https://ds.murata.com/simsurfing/mlcc.html?partnumbers=%5B%22GRM188Z71A475KE15%22%5D).

## Checks

- Zero KiCad DRC, open connections, schematic parity findings or ERC violations across the three boards. The diagnostic run with additional checks enabled reported generic symbol footprint-filter notices for the verified connector/contact footprints. Reports state the enabled checks and severities.
- Compared all 719 native pin assignments, 245 main schematic references, surviving footprints, board edges, and track identity and geometry before and after the audit. Only the five Hall-related pad assignments, Hall routes, their obsolete pull-up branch, one ground endpoint and the new stitches changed. The main-board outline, existing component positions, high-speed centre lines and stack are retained.
- Checked all 49 keypad switch/diode paths and verified power source isolation, default charge inhibit, USB-C polarity and pull-downs, camera and adapter supplies, motor output polarity, flash select, RF launch and the bridged speaker output against the exported netlist. The corrected assembly lists match the native placement coordinates, rotations and footprint sets.
- Rechecked the display and camera interface pair lengths and mapped the inner-plane reference geometry. The main CSI pairs have at most 0.235 mm of planar mismatch and the main-plus-adapter DSI legs differ by at most 0.08 mm within a pair. The PCB-only DSI lane lengths differ by about 1.85 mm between pairs before accounting for via barrels or the flex. The adapter's spacing varies around the fanouts. The main USB FS route has a long shared trunk and an unequal Type-C fanout. Short gaps in adjacent plane coverage at vias and connector launches are included in the geometry data. These factors need signal testing with the selected cable and stack. [Espressif routing guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html)

## First assembled unit

1. Confirm the fabricator's impedance and assembly preview, including J2 viewed from the back, exact component sourcing, and the finished carrier thickness.
2. Start with the battery and peripherals disconnected and JP1 open. Check the bench input and 3.3 V rail first. Verify USB in both plug orientations, then measure supply ripple, regulator load response and RF with the intended antenna.
3. Check cable orientation and unpowered continuity. Verify the panel rails, reset and backlight current, then run the Focus initialization and check the display and camera links at the intended speed.
4. Test GPIO51 and GPIO52 separately before connecting the motor. Verify endpoint polarity, the signal at each end of the stroke, motor startup and stall current, and stop behavior with the actual mechanism. U10 is a 250 mA regulator. The INEED catalog gives 60 mA reference running current but provides no guaranteed stall current. Repeat the sensor check during speaker playback. The speaker gasket has 0.23 mm modeled clearance to the screen at the proposed height. Verify compression and physical clearance.
5. Keep charging disabled until the actual protected pack, harness polarity, NTC window and charge behavior are qualified.

[Power qualification](../../docs/power-qualification.md) · [Focus adapter](../../focus-display-adapter/README.md) · [Speaker carrier](../../speaker-contact-carrier/README.md)
