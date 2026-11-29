# Centered Newhaven display and touch connector study

**13 November 2026.** The production PCB remains the 12 November Rev1 battery-flip board. The [staged KiCad project](../../../../docs/kicad-history.md#fit-and-display-prototypes) implements a candidate connector layout and pin map. The mechanical fit and board routing require further work before fabrication. The existing fabrication package corresponds to the production PCB and predates the centered-screen candidate.

## Glass position in the enclosure

Center the glass over U1 and the upper PCB at **KiCad X 97.80 mm** or **Fusion X 47.50 mm**. In the screen-facing view, the 76.90 mm glass spans **X 59.35–136.25 mm**. Newhaven's TFT tongue is centered 32.95 mm from glass left and the CTP tongue is centered 50.40 mm from glass left. The tongue centers are **X 92.30 and 109.75 mm**, respectively. Both tails exit toward the keys, along +Y. A 180° return into a +Y-facing slot presents their contacts upward while preserving the lateral pin order. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

The older enclosure audit puts the uppermost keycap edge at **KiCad Y 75.35 mm**. A nominal 1 mm gap puts the new glass between **Y 10.45 and 74.35 mm**, or **Fusion Y 1.12–65.02 mm**. Retaining the old glass top datum at KiCad Y 19.33 would put the new bottom at Y 83.23, overlapping the first key row in plan by 7.88 mm. The forward position is a starting point for the enclosure model. Check the top wall, camera sweep and first keycap travel at the real glass position. [Plan and section](../panel-fit.png)

The earlier enclosure reservation has a front datum at **Fusion Z 1.15 mm** and F.Cu at **Z 5.01 mm**, giving 3.86 mm of depth from the front datum to the board. The Newhaven panel is 4.95 ± 0.30 mm thick. The U1 STEP envelope rises 2.50 mm above F.Cu under the glass, so the stack needs **7.45 mm nominal or 7.75 mm with the panel at maximum thickness**, plus assembly clearance and remaining tolerances. The existing depth is short by 3.59 mm nominal. These values are from the saved enclosure audit and the PCB module model. Measure the actual new seat and adjust the enclosure/board registration together. [Fusion audit](../../../mechanical/fusion360/Phase27Prototype/reports/final-native-audit.json) · [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

## Staged PCB layout

| Ref | Candidate part | KiCad X, Y | Layer / rotation | Panel mapping |
|---|---|---|---|---|
| J61 | Omron XF2M-4015-1A, 40 contacts, 0.50 mm pitch | 92.30, 73.50 mm | F.Cu / 0° | Socket pad n mates with TFT pin 41 − n |
| J62 | Omron XF3M(1)-0615-1B, 6 contacts, 1.00 mm pitch | 110.95, 70.05 mm | F.Cu / 0° | Socket pad n mates with CTP pin n |
| R36 | Existing USB_EN1 pulldown | 108.60, 76.05 mm | F.Cu / 0° | Moved clear of the touch socket |

Both candidate connectors have dual-sided contacts and slots facing the keys. The mounting drawings place pad 1 at low X in this orientation. TFT pin 1 is at high X and touch pin 1 at low X, so the staged schematic and PCB reverse the 40 TFT connections. The J62 center is 1.20 mm to the right of the natural tongue center to clear adjacent parts. The 3D render uses approximate connector bodies. [Omron XF2M drawing](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf2m.pdf) · [Omron XF3M drawing, PDF p. 5](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf3m_xf2m.pdf) · [3D view](../centered-connectors-3d.png)

All 46 staged signal pads passed a KiCad geometry and net-map comparison against the panel pinout. Examples include J61.40 → TFT 1 LED_K, J61.39 → TFT 2 LED_A, J61.36 → TFT 5 VDD, and J61.12 → TFT 29 RESX. J62 pads 1–6 are +3V3, GND, SCL, SDA, open, and RESET. J61 full pad map (archive reference `j61-pad-map.csv`) · J62 full pad map (archive reference `j62-pad-map.csv`)

## Verification status

| Check | Production Rev1 | Centered-screen candidate |
|---|---:|---:|
| DRC findings | 0 | 24 dangling traces/vias |
| Open connections | 0 | 5 |
| Schematic parity findings | 0 | 0 |
| Schematic ERC violations | 0 | 0 |

The five candidate opens are on keyboard row 3, regulator enable, display reset (two connections) and USB_EN1. The staged DSI pairs have planar skew of **0.098 mm clock, 0.454 mm data 0 and 7.223 mm data 1**. The clock and data pairs also have unequal via counts. The data routes need redesign and matching against the project's 0.254 mm guideline. The staged DSI ground-reference check found coverage away from the through-via transitions. The board outline, camera holes and cutout, key pads, J2, D50, CSI, USB data, RF and switching-node tracks match the production geometry. [Candidate DRC](candidate-drc.json) · [Candidate ERC](candidate-erc.json) · [Ground reference check](candidate-coverage.json)

- Production PCB SHA-256 `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`.
- Staged PCB SHA-256 `c51386731d61683c57d984f567f4f48a82d1e92b5f5d7327ce7da59b07d2bc27`.

## Measurements for the final connector and seat

Newhaven gives 2.85 ± 0.30 mm of exposed copper on the touch tail, while Omron's XF3M(1) drawing shows a 3.50 mm minimum recommended exposed length and 4.50 mm minimum reinforcement. Its recommended tongue width is 6.88–7.07 mm, while the Newhaven tolerance is 6.90–7.10 mm. Confirm connector compatibility on the actual sample or obtain written mating approval before selecting this socket. The sample check also needs the TFT tongue width, full seating, and contact wipe. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf) · [Omron XF3M drawing, PDF p. 5](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf3m_xf2m.pdf)

Register the centered glass to the enclosure with the board and camera in place. Record the rear-glass-to-F.Cu gap, the actual keyward exit edge, and each seated tongue's position, contact face and pin-1 end. Check the free bend radius, strain relief and latch sweep with the first key row in place. Verify unpowered continuity through the seated flexes before display power.
