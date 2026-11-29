# pop!calc thin-redesign archive

[Archived thin PCB package](../../fabrication/thin-main-first-article/README.md) · [V7 registration PCB STEP](fit/popcalc-thin-main-top-bar.step) · [Display flex supplier request](../../display-flex-thin/README.md) · [Current enclosure with exam window](../../mechanical/print-v7-exam/README.md) · [Stock-tail camera extension](../stock-camera/README.md)

[Current editable Fusion assembly](../../mechanical/fusion360/V7/README.md) · [Restore the thin KiCad project](../../../docs/kicad-history.md#thin-main-board)

The last thin board revision moved C14–C17 next to U4. The V7 registration STEP shows the earlier capacitor positions. The new footprints have a separate installed and insertion clearance check. [Capacitor fit check](../pcb-power-display-20261129/cap-fit.json)

The sections below describe the V5 and V6 development studies. The current V7 build is 14.52 mm deep at the sleeve and uses the front-side PCB and battery lead routing in the [current validation record](../single-sided-20261129/README.md).

V5 has a flat **15.42 mm body**, **16.16 mm over the provisional keys**, 1 mm wraparound walls and removable end caps. The maximum body depth is 3.20 mm less than V4. The 0.35 mm extension at the top gives the speaker room ahead of the glass. The Focus LCD remains centered.

## Mechanical design

- The Focus panel sits 1.50 mm lower. A passive display flex connects the existing Hirose panel socket to J61. The socket sits on a local stiffener above the processor. The PCB now carries the display's 1.8 V regulator, open-drain reset buffer and associated passives. The display tail and socket are modeled with a 0.92 mm static bend radius. Confirm this radius and connector access on a sample.
- The speaker moves 1.10 mm towards the top cap and 0.25 mm down. The carrier has a larger J64 plug relief. The wire routing and gasket duct moved with the speaker.
- The 15-way camera termination uses solder lands at the former J60 signal positions. The camera flex still runs under the display. A lower landing and a 10 mm-wide section jogged 2.5 mm inboard keep it clear of the WSON package while keeping the 34.5 mm developed length and 2.45 mm rolling bend radius. The maximum modeled flex height leaves **0.40 mm** below the maximum-thickness LCD. The 15 signal pads retain their original positions and continuity. The flex needs a stationary strain relief, a reviewed soldering process and repeated-motion and CSI tests.
- The rear bay uses the nominal LiPol LP356888 cell envelope (68 × 88 × 3.5 mm, 3,000 mAh catalog rating) with its starting edge at KiCad Y 89.40 mm, a 0.75 mm gap to the rear of the PCB and 1 mm extra depth. Confirm the finished protected pack, lead exit and continuous current rating with the supplier before building. [LiPol catalog](https://www.lipolbattery.com/lipoly-battery.html)

## Passive display flex connections

The new interconnect needs a 100 Ω differential design for the three DSI pairs. Use the existing 40-position Omron tongue geometry at J61 and the stock Focus panel's Hirose connector. Retain the first-row key relief in the assembly until physical key travel is verified.

| Signal | Main J61 | Focus panel pin |
|---|---:|---:|
| IOVCC 1.8 V | 1 | 7 |
| Conditioned active-low reset | 5 | 9 |
| VCI 3.0 V | 8 and 36 | 6 |
| LED anode / cathode | 39 / 40 | 4 / 2 |
| DSI clock + / − | 22 / 21 | 14 / 15 |
| DSI data 0 + / − | 28 / 27 | 17 / 18 |
| DSI data 1 + / − | 25 / 24 | 11 / 12 |
| Ground | 6, 7, 9, 14–20, 23, 26, 29, 37 | 10, 13, 16, 19, 20 |

Omit J61 pin 12 from the flex. It still carries the 3.3 V host reset into the onboard buffer. Focus pin 8 (TE) remains open, as do panel pins 1, 3 and 5. Verify connector face and polarity by unpowered continuity. [Focus panel specification](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)

## Prototype verification

The CAD fit check samples the camera and rolling ribbon at 0.5 mm intervals through the 8 mm stroke. The enclosure check uses the retainer geometry, a maximum-thickness panel envelope, both cable routes, speaker assembly, the first-row key travel and the battery clearance envelopes. The cable solids show the intended fit. Flex copper artwork and supplier stackups, a finished battery drawing and a first-article dry fit and electrical test remain release gates.

KiCad 10.0.5 reports **0 DRC violations, 0 unconnected items, 0 schematic parity issues and 0 ERC violations**. The existing DSI and CSI copper geometry and the PCB outline are preserved. The display regulator circuit uses local routes on the rear and on In2.Cu. [DRC](checks/drc.json) · [ERC](checks/erc.json) · [Electrical delta](checks/electrical-delta.json) · [Mechanical fit](checks/mechanical.json)

The [retracted ribbon](fit/thin-camera-flex-0mm.step), [deployed ribbon](fit/thin-camera-flex-8mm.step), [display flex](fit/screen-flex.step) and [speaker stack](fit/thin-speaker.step) can be imported with the PCB datum. STEP X is KiCad X, STEP Y is negative KiCad Y, and Z is measured from the rear PCB datum. [Camera flex profile data](fit/camera-route.json)

The [stock-camera fit study](../stock-camera/README.md) keeps the original Waveshare module and ribbon, uses these same J60 solder lands, and adds a detachable rolling extension in the V6 inset case. Its STEP models and 17-position clearance data describe the updated camera path.

## V6 circular keypad

[Archived thin PCB package](../../fabrication/thin-main-first-article/README.md) · [Display flex supplier request](../../display-flex-thin/README.md) · [Current enclosure with exam window](../../mechanical/print-v7-exam/README.md) · [Stock-tail camera extension](../stock-camera/README.md)

[Editable Fusion assembly](../../mechanical/fusion360/popcalc-wraparound-enclosure-v6-round-keys.f3d) · [Keypad preview](fit/round-keypad-preview.png) · [Key travel check](checks/round-keys.json)

V6 uses 49 circular caps with shallow convex faces and rounded shoulders. The function keys are 9.30 mm in diameter and the number and operator keys are 10.80 mm. Each circular aperture follows its KiCad switch centre and leaves 0.30 mm nominal clearance per side. The caps clear the enclosure at all 196 sampled poses from rest to 0.40 mm down. Two hidden flange reliefs clear the bottom screw mounts. The assembly measures 15.42 mm across the body and 16.16 mm over the keys. Verify physical actuation and fit with the chosen prototype process. [Casio design reference](https://edu.casio.com/intl/calculators/scientific/fx991cw/)

## Shared-profile enclosure

The [optimized Fusion assembly](../../mechanical/fusion360/popcalc-wraparound-enclosure-v6-optimized.f3d) takes its sleeve and end caps from the same editable master sketch. All four corners use 4 mm radii. The section was perturbed and restored to verify that it drives all three parts. The timeline uses 107 entries and 29 fully constrained sketches, with two patterned key families and shared front openings. The updated cap collars clear the sleeve. [Native checks](checks/shared-profile-native.json) · [Key and cap checks](checks/shared-profile-fit.json) · [Assembly fit](checks/shared-section-assembly-fit.json)

[Print V1](../../mechanical/print-v1/README.md) adds front-loaded keys, LCD seats, oriented print meshes and finish artwork.
