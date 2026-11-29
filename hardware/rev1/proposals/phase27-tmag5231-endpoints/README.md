# TMAG5231 SOT-23 endpoint sensor study

This is an isolated, unapproved two-sensor review. It does not alter the production schematic, PCB, charging path, motor driver, GPIO allocation, connector, or Fusion geometry. Open `sensor-review.kicad_pro` in KiCad to review the native sheet.

## Candidate and electrical contract

Both U5201/U5202 use the exact orderable **TI TMAG5231C1GQDBZR**. TI lists this MPN as active in SOT-23 (DBZ), 3-pin, −40°C to 125°C. The manufacturer datasheet identifies the `C1G` variant as omnipolar, active-low, push-pull, with a nominal 3mT operate threshold / 0.8mT hysteresis and 216Hz nominal sampling. It operates from 1.65V to 5.5V. Thus VO4_1V8 is within the specified range. SOT-23 body is nominally 2.92 × 1.30mm; package outline maximum height is 1.12mm. These values fit the <=6mm component-height target at the package level, not a verified assembled board/mechanical envelope.

Primary sources: [TI exact MPN page](https://www.ti.com/product/TMAG5231/part-details/TMAG5231C1GQDBZR) and [TMAG5231 Rev D datasheet](https://www.ti.com/lit/ds/symlink/tmag5231.pdf). TI currently marks the MPN active but reports no direct TI inventory; sourceability at a named distributor, home assembly availability, and current stock need checking before ordering.

Each sensor output is modeled as a replacement for one proposed active-low endpoint net. C5201/C5202 are local 100nF bypass capacitors, with exact MPNs pending. R5201/R5202 represent the existing 100k host pull-ups to VO4_1V8; they are not new production parts. Push-pull output means these pulls are not required for normal operation, but they illustrate the real host bias and power-loss ambiguity.

**Existing proposed J52 has three pins: retracted signal, GND, deployed signal. It cannot carry sensor power plus two separate returns and ground for a pair of off-board Hall sensors.** X5201 is only a nonphysical four-wire review boundary (1.8V, GND, deployed signal, retracted signal). This does not select or authorize a connector change. The alternative of putting both sensors on the main board has not been modeled mechanically.

## Failure and motion limits

The sensor outputs are push-pull while powered. If a sensor or its 1.8V supply is absent and its output becomes high impedance, the existing 100k pull-up can hold the endpoint net HIGH, which looks inactive/clear. This is not a fail-safe sensor-power-loss indication. Open/short conductors, stuck outputs, incorrect magnet placement, or field interference may also appear clear.

Hall endpoint sensing is **not an independent motor stop**, independent safety permit, obstruction/force detector, or latched fault. Do not wire it around an approved hardware stop/latch or infer safety from this sensor sheet or a clean ERC.

TI specifies the `C1G` sampling frequency from 136Hz minimum to 374Hz maximum (sampling period 2.67–7.35ms). At the historical 12mm/s travel screen, one maximum 7.35ms sampling interval corresponds to **0.0882mm** of travel before GPIO processing, filtering, driver braking, coast, and mechanical compliance. Actual peak speed, sensor startup phase, full response, braking, and coast remain unknown; no measured stopping bound is established. The magnet field/size/orientation, trip and release distances, motor stray-field immunity, physical fit, tolerances, reset/brownout behavior, and full-stroke repeatability are also unverified.

## Validation

Rebuild and check with:

```powershell
python hardware/tools/build_tmag5231_endpoint_review.py
```

The builder exports a native KiCad netlist and ERC report, asserts the sensor pin functions, local bypass connections, existing host pull-up representation, and X5201's four review-boundary pins, then writes `pin-net-review.csv`, `bom-review.csv`, and `evidence/audit.json`. Current native result: **ERC 0 errors / 0 warnings; all expected pin/net assertions pass**. This validates schematic connectivity and rule checks only; there is no physical test, PCB, timing, magnetic, motor, stop-distance, fit, or safety validation.
