# Rev2 Direct first-try audit · 12 December 2026

Scope: schematic-to-PCB pad/net parity, primary datasheet checks, firmware/hardware agreement, and the
reproducible native checks. No physical board has been measured yet; every item below that needs a
meter is listed as a first-power gate, not as a CAD result. The current board
(SHA-256 `6dc31e5c9a533bc3182417e9dc9133fb6a3032df343acb2ecc2e02b5631412c2`) includes the R37/R1
ILIM strap described below; fabrication, allocation and physical-test gates remain open exactly as
in [the prototype status](prototype.md).

## Claims checked and rejected (do not “fix”)

- **LCD reset polarity through U16 is correct.** TI's SN74LVC1G07 function table is
  A = L → Y = L; A = H → Y = Z, with R100 pulling Y high. That is a non-inverting open-drain buffer:
  GPIO32 low asserts the panel reset, GPIO32 high releases it. The firmware sequence in
  `firmware/main/focus_p4.cpp` (high 1 ms, low 10 ms, high 120 ms, DCS init, reset asserted in
  `stop()` before power removal) is therefore correct as written. Do not invert it.
- **D51 (backlight boost diode) orientation is correct:** anode to `BL_SW`, cathode to
  `LCD_LED_A`, matching the TPS61169 boost direction.
- **Focus timings in firmware match the vendor example.** Running
  `firmware/tools/check_focus_panel.py` on the pinned E30RA example (SHA-256
  `e63a78f6…`, evidence copy in `D:\popcalc-offload\prototype-completion-20261211`) reports
  31 MHz pixel clock, hsync 4, hbp 40, hfp 20, vsync 4, vbp 60, vfp 30, 60.111 Hz refresh —
  identical to the constants in `focus_p4.cpp`. The same spec's pin table matches J61 exactly
  (pin 8 is TE, “leave open”, as wired; VCI range 2.5–3.6 V covers the 3.0 V U7 rail;
  IOVCC 1.65–3.3 V covers the 1.8 V U15 rail).
- **MAX98357A `GAIN_SLOT` left open is intentional:** the datasheet gain table selects 9 dB for
  “unconnected”. The speaker test tone is safe at that gain.
- **TPS63070 output capacitance is in range.** TI lists total VOUT capacitance 15/47/470 µF
  (min/typ/max) and permits 100 µF nominal with the fitted 1.5 µH inductor; the board's
  4 × 22 µF + 10 µF nominal (~98 µF, less after bias derating) is inside that. Still scope TP10
  for ripple/oscillation at first regulator test.
- **Single-pin nets are intentional:** J1 SBU pads, J61 connector NCs, J60 pin 12, U1 crystal/reserved
  pads, BQ24074 `ITERM`/`PGOOD`/`CHG` outputs, TPS63070 `FB2`, TPS22919 NC pins, and the
  MAX98357A NC pins all have datasheet or vendor-example support.

## GPIO39–48 / VO4 decision: no change without a measurement

Waveshare documents the module's VO4 output (U1 pad 66) as **1.8 V by default**, setting the
GPIO39–48 (VDD_IO_5) domain. Worst-case comparison at VO4 = 1.8 V:

| Load | Requirement | ESP32-P4 worst case at 1.8 V | Verdict |
|---|---|---|---|
| MAX98357A digital inputs (BCLK/LRCLK/DIN) | VIH ≥ 1.3 V | VOH ≥ 0.8 × 1.8 = 1.44 V | Passes, thin margin |
| MAX98357A `SD_MODE` enable | B2 trip max 1.5 V for “left” | VOH ≥ 1.44 V | Left mode not guaranteed; test tone sends identical samples to both slots, so Left/Right/Mix all reproduce it |
| MAX98357A `SD_MODE` shutdown | B0 trip max 0.355 V | VOL ≤ 0.1 × 1.8 = 0.18 V | Shutdown guaranteed |
| TPS22919 ON (GPIO47) | VIH ≥ 1.0 V | VOH ≥ 1.44 V | Passes |
| BQ24074 EN2 (GPIO46 net) | VIH ≥ 1.4 V | Strapped to ~1.86 V nominal via R37 220 kΩ to +3V3 into the ~285 kΩ internal pull-down | Passes with margin; within GPIO46 recommended max (VO4+0.3 = 2.1 V) — measure on hardware |

Decision: **do not raise VO4 to 3.3 V; do guarantee the 1.8 V domain in firmware.** Espressif's
hardware guidelines state the VDDO_3/4 default output is 0, which conflicts with Waveshare's
“1.8 V by default” module documentation — so `pc::ensure_io5_domain()` now acquires LDO4 at
1.8 V (idempotent) before the speaker test or display enable drives GPIO39–48. 1.8 V is the
module's intended domain and every carrier load is proven above at that level; no load needs
3.3 V. On the first article, still measure U1.66 (VO4) and the GPIO42/`SD_MODE` high level before
drawing speaker conclusions. A carrier test point on this bank would help a future revision.

## First-power gates added by this audit

See the expanded checklist in [the startup revision](startup-revision-20261212.md). The load-bearing
ones, in order:

1. **Manual states before power:** SW53 in RUN (pins 5–6 closed, 4–5 open), JP3 pin-1 identity
   (TP10 ↔ pin 1, TP13 ↔ pin 2), JP1 open. These legends sit on F.Fab, not silkscreen, so the probe
   map — not the silk — is the authority.
2. **Bench power first, then prove USB-only:** the R37/R1 strap puts the BQ24074 in ILIM mode
   (366–483 mA) once +3V3 rises, ~200 ms before U17 releases reset — ngspice shows SYS_RAW
   collapsing to ~2.3 V at the old 100 mA limit under a 0.75 W boot load and holding up at
   366 mA. Still commission on J3/JP3 2–3 for the first flash, then measure USB boot input
   current and the EN2 level before claiming USB-only boot from an unknown host (a strictly
   unconfigured legacy hub port remains the residual risk of the fixed ≤500 mA strap).
3. **Reset with U1 fitted:** scope TP1 against TP13, hold SW50 ≥ 10 ms (the module adds capacitance
   on `P4_EN` that the board-only simulation did not model).
4. **C6 boot strap (resolved on paper):** ESP32-C6 GPIO9 has a 45 kΩ internal pull-up by default
   (C6 datasheet/TRM Table 9.2-1), so `C6_BOOT_N` boots SPI from flash unaided; the module's six
   51 kΩ resistors R82–R87 are the P4 SDIO pull-ups (GPIO14–19), not C6 straps. Carrier R10 holds
   `C6_BOOT_EN` high so SW52 download entry is the valid GPIO8=1/GPIO9=0 combination. Still
   confirm the C6 UART banner on TP3/TP4 at first power as a sanity check.
5. **Camera:** continuity through the coupler/flex (especially pins 11–15), measure the actual
   XCLK frequency, and get the SCCB ID before CSI capture. Published references disagree on
   pin 12 (status-LED enable vs sensor-clock enable, both active-high) and on pin 11
   (power-enable active-high vs reset active-low); pin 11 high satisfies both pin-11 readings,
   so tie pin 12 high at the flex tail as well — high is safe under both pin-12 readings. The
   sensor clock is generated on-module on Pi-compatible OV5647 boards.
6. **Motor:** current-limited supply, hand-cycle both Hall endpoints (GPIO51/52) before PWM, and
   prove in1-extends polarity unloaded. There is no current sense or stall feedback on this board.
   Thermal corner: the MCP1700 motor LDO dissipates `(SYS_RAW − 3.0) × I`; at a candidate-motor
   stall of ~200 mA from 5.5 V that is ~0.5 W in SOT-23 (ΔT ≳100 °C — thermal cycling risk),
   versus ~0.24 W from a full battery. Measure run/stall current at 3.0 V before sustained motion.
7. **Keypad image:** use the focus bench image built with `--verified-matrix`; the commissioning
   image blocks the matrix by design and makes a good keypad look dead.

## Verification rerun

- `python hardware/tools/check_prototype.py <temp-dir>`: 0 DRC violations, 0 unconnected,
  0 schematic-parity issues, 0 ERC findings; 257 front footprints, 718 through vias,
  5,371 routed segments, 236 machine placements, U1 hand-fitted, paste/mask coverage verified
  for all machine placements.
- `check_focus_panel.py` on the pinned vendor example: timings and pixel clock match firmware
  (above).
- ngspice startup screen (48 cases) rerun unchanged; see
  [the startup revision](startup-revision-20261212.md). Behavioral only — it excludes the module.
  The ILIM strap screen (above) is likewise behavioral.
- Firmware builds with the VO4 acquire (`pc::ensure_io5_domain()` at 1.8 V): peripheral-bench
  and `--verified-matrix` Focus images both compile/link for ESP32-P4 rev3 (ESP-IDF 6.1). No
  hardware test claimed.
- Live JLCPCB catalogue check: all 61 distinct assembly codes showed positive public presale
  quantities; nothing is reserved and CAM approval is still outstanding.
