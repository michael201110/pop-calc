# Centered Newhaven display and touch connector study

**Production update, 14 November 2026.** The Kyocera layout and updated TFT pin map are installed in the main KiCad project. This page records the earlier connector trials. See the [installed layout and fabrication files](../display-centered-20261114-production/README.md).

**13 November 2026.** The [archived centered-display KiCad project](../../../docs/kicad-history.md#fit-and-display-prototypes) passes native DRC, connectivity, schematic parity and ERC. The production Rev1 project and existing fabrication package use the battery-flip layout. The centered-display revision still needs connector mating verification.

## Glass position and clearance for a future enclosure

Center the glass over U1 and the upper PCB at **KiCad X 97.80 mm** or **Fusion X 47.50 mm**. In the screen-facing view, the 76.90 mm glass spans **X 59.35–136.25 mm**. Newhaven's TFT tongue is centered 32.95 mm from glass left and the CTP tongue is centered 50.40 mm from glass left. The tongue centers are **X 92.30 and 109.75 mm**, respectively. Both tails exit toward the keys, along +Y. A 180° return into a +Y-facing slot presents their contacts upward while preserving the lateral pin order. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

The historical key layout puts the uppermost keycap edge at **KiCad Y 75.35 mm**. A nominal 1 mm gap puts the new glass between **Y 10.45 and 74.35 mm**, or **Fusion Y 1.12–65.02 mm**. Confirm the keycap position and travel, camera sweep, and wall clearance when designing the enclosure. The earlier diagram records the comparison with the retired split-shell concept. [Historical fit study](panel-fit.png)

There is no current enclosure. The Newhaven panel is 4.95 ± 0.30 mm thick and the U1 STEP envelope rises 2.50 mm above F.Cu. Allow **7.45 mm nominal or 7.75 mm with the panel at maximum thickness** from the panel face to F.Cu, plus assembly clearance and remaining tolerances. The previously reported 3.59 mm shortfall used the retired split-shell dimensions. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

## Staged PCB layout

| Ref | Candidate part | KiCad X, Y | Layer / rotation | Panel mapping |
|---|---|---|---|---|
| J61 | Omron XF2M-4015-1A, 40 contacts, 0.50 mm pitch | 92.30, 73.50 mm | F.Cu / 0° | Socket pad n mates with TFT pin 41 − n |
| J62 | Omron XF3M(1)-0615-1B, 6 contacts, 1.00 mm pitch | 110.95, 70.05 mm | F.Cu / 0° | Socket pad n mates with CTP pin n |
| R36 | Existing USB_EN1 pulldown | 108.60, 76.05 mm | F.Cu / 0° | Moved clear of the touch socket |

Both candidate connectors have dual-sided contacts and slots facing the keys. The mounting drawings place pad 1 at low X in this orientation. TFT pin 1 is at high X and touch pin 1 at low X, so the staged schematic and PCB reverse the 40 TFT connections. The J62 center is 1.20 mm to the right of the natural tongue center to clear adjacent parts. The 3D render uses approximate connector bodies. [Omron XF2M drawing](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf2m.pdf) · [Omron XF3M drawing, PDF p. 5](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf3m_xf2m.pdf) · [3D view](centered-connectors-3d.png)

All 46 staged signal pads passed a KiCad geometry and net-map comparison against the panel pinout. Examples include J61.40 → TFT 1 LED_K, J61.39 → TFT 2 LED_A, J61.36 → TFT 5 VDD, and J61.12 → TFT 29 RESX. J62 pads 1–6 are +3V3, GND, SCL, SDA, open, and RESET. [J61 full pad map](j61-pad-map.csv) · [J62 full pad map](j62-pad-map.csv)

## Verification status

| Native KiCad 10.0.5 check | Production Rev1 | Centered-screen candidate |
|---|---:|---:|
| DRC findings | 0 | 0 |
| Open connections | 0 | 0 |
| Schematic parity findings | 0 | 0 |
| Schematic ERC violations | 0 | 0 |

All five open connections in the earlier stage are closed. The local low-speed reroutes use In2.Cu where necessary. The filled reference polygons cover the checked DSI, CSI, USB FS and RF trace centerlines away from via transitions. The board outline, camera holes and cutout, key pads, J2, D50, CSI, USB data, RF and switching-node tracks match the production geometry. [Candidate DRC](candidate-drc.json) · [Candidate ERC](candidate-erc.json) · [Ground reference check](candidate-coverage.json)

| MIPI pair | Positive planar length | Negative planar length | Intra-pair skew | Through vias per signal |
|---|---:|---:|---:|---:|
| Clock | 15.134 mm | 15.117 mm | 0.017 mm | 2 |
| Data 0 | 15.641 mm | 15.641 mm | <0.001 mm | 4 |
| Data 1 | 15.270 mm | 15.187 mm | 0.083 mm | 2 |

All three pairs meet Espressif's 0.254 mm planar intra-pair length guideline. The longest and shortest trace lengths differ by 0.524 mm, within the 0.762 mm inter-pair length guideline in plan. Each pair has equal via counts on its two lines. The two extra vias per data-0 line and uncoupled portions still need signal-integrity evaluation for timing and impedance. [Espressif MIPI layout guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html)

- Production PCB SHA-256 `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`.
- Centered-screen candidate PCB SHA-256 `78d79138ed54d1398416271dde1f49dcd04529770ccfc2fb924a54c242ce4d5a`.

## Measurements for the final connector and seat

Newhaven gives 2.85 ± 0.30 mm of exposed copper on the touch tail, while Omron's XF3M(1) drawing shows a 3.50 mm minimum recommended exposed length and 4.50 mm minimum reinforcement. Its recommended tongue width is 6.88–7.07 mm, while the Newhaven tolerance is 6.90–7.10 mm. Confirm connector compatibility on the actual sample or obtain written mating approval before selecting this socket. The sample check also needs the TFT tongue width, full seating, and contact wipe. [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf) · [Omron XF3M drawing, PDF p. 5](https://omronfs.omron.com/en_US/ecb/products/pdf/en-xf3m_xf2m.pdf)

Molex 52207-0660 is a top-contact option. Its series drawing shows the spring contact about 2.05 mm from the seated cable tip and recommends at least 2.70 mm of exposed copper. Newhaven's nominal 2.85 mm meets that recommendation, while the 2.55 mm lower tolerance does not. The Molex footprint courtyard overlaps those of J61 and U2 at the tested center location. The Molex routing experiment closed all nets but still requires mechanical placement changes. [Molex product](https://www.molex.com/en-us/products/part-detail/522070660) · [Molex 52207 drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/522/52207/522070660_sd.pdf)

Register the centered glass to the PCB and camera. Record the rear-glass-to-F.Cu gap, the actual keyward exit edge, and each seated tongue's position, contact face and pin-1 end. Check the free bend radius, strain relief and latch sweep with the first key row in place. Verify unpowered continuity through the seated flexes before display power.

### 14 November connector recheck

Kyocera AVX 086224006001800+ is a six-pin, 1 mm-pitch top-contact slide-lock socket. Its drawing calls for 2.50 mm minimum exposed contacts, 7.00 ± 0.10 mm tongue width, and 0.30 ± 0.05 mm mating thickness. These match the Newhaven drawing ranges with 0.05 mm worst-case margin on exposed length. The specified 0.65–0.77 mm contact width also covers Newhaven's 0.65–0.75 mm. Confirm the flex's individual pitch tolerance and how its stiffener seats with a sample. Distributor stock for the exact six-pin part has yet to be confirmed. [Kyocera drawing BJS6224045](https://ele.kyocera.com/assets/products/connector/drawing/BJS6224045.pdf) · [Newhaven Rev 4, PDF p. 4](https://newhavendisplay.com/content/specs/NHD-3.5-640480EF-MSXP-CTP.pdf)

A placement sweep used the drawn signal and anchor lands, the connector body and the 2.6 mm open-slider allowance. It covered X 108.25–112.75 mm near the natural tongue center and signal-pad-row Y 59.50–72.00 mm at 0.10 mm intervals. No tested position cleared the existing component courtyards and high-speed copper together. A candidate at X 109.55 mm and signal-pad-row Y 68.10 mm cleared the checked MIPI copper, but needs changes around J61 and R36 plus clearance for the slider near C59. The centered-screen PCB and production fabrication files retain their previous revisions.

Amphenol F52Q-1A7H1-11006 requires 4.00 mm of exposed contacts. The GCT FFC3B11-06-T and Kyocera 6227 require 3.00 mm. They do not cover the Newhaven drawing's 2.55 mm lower limit. The [passive flex test board](flex-fit-test/README.md) provides individual probe pads for the Kyocera, the Newhaven-recommended Molex 52271-0679, and the staged Omron TFT connector.
