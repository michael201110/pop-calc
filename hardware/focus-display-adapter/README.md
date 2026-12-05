# Focus LCDs display adapter

The Focus E30RA-I-MS550-N is centered above the keys, with its native 480 × 854 image rotated into landscape. Its outline spans KiCad X 60.965–134.635 mm and Y 29.30–71.34 mm. It sits 6.00–6.20 mm below the stepped top edge of the PCB and 4.01 mm above the first-row key envelope. [Panel drawing and pinout](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)

## KiCad projects

- [Main board](../archive/rev1-bench/popcalc.kicad_pro) uses J61 as the adapter host. Fit R94 with Yageo RC0603FR-0711R3L (11.3 Ω ±1%) for 18.1 mA nominal at full brightness. J62, C51 and the touch-only connections were removed. [Touch circuit source backup](../backups/popcalc-before-touch-removal-20261124.zip). [Backlight driver datasheet](https://www.ti.com/lit/ds/symlink/tps61169.pdf)
- [Display adapter](popcalc-focus-adapter.kicad_pro) is a 0.80 mm four-layer board. J1 is Omron XF2M-4015-1A. J2 is the panel manufacturer’s recommended Hirose FH12-20S-0.5SH(55), with the panel flex entering from the left and pin 1 toward the top of the calculator. [Omron connector datasheet](https://components.omron.com/system/files/2025-03/datasheet_pdf/G146-E1.pdf) · [Hirose connector drawing](https://www.hirose.com/en/product/p/CL0586-0524-9-55)
- The adapter supplies the panel with the main board’s switched 3.0 V VCI and a local 1.8 V IOVCC rail. The open-drain buffer translates reset to 1.8 V. The panel’s optional TE output is open.

| Signal | Main J61 / adapter J1 | Panel J2 |
|---|---|---|
| LED anode / cathode | 39 / 40 | 4 / 2 |
| VCI | 8 and 36 | 6 |
| IOVCC | Local 1.8 V regulator | 7 |
| Reset | 12 through U2 | 9 |
| DSI clock P / N | 22 / 21 | 14 / 15 |
| DSI data 0 P / N | 28 / 27 | 17 / 18 |
| DSI data 1 P / N | 25 / 24 | 11 / 12 |
| Ground | 6, 7, 9, 14–20, 23, 26, 29, 37 | 10, 13, 16, 19, 20 |

## Host cable for the first article

[50 mm straight flex artwork and supplier request](../focus-bench-cable/README.md)

Use this active adapter with the [Rev1 front-assembly main board](../fabrication/rev1-20261129-single-sided/RELEASE.md). The [slim enclosure prototype](../validation/thin-redesign/README.md) uses a different board and a passive display flex. Its display power and reset come from main J61 pins that are open on the Rev1 bench board.

For the powered open-bench test, request a sample cable with these requirements. Keep the main board and adapter accessible and support the cable in a broad bend away from the connector mouths.

- Fit both XF2M-4015-1A sockets. Each gold-plated tongue has 40 contacts at 0.50 mm pitch, 19.50 ± 0.05 mm first-to-last contact span, 20.50 ± 0.05 mm width and 0.30 ± 0.05 mm thickness. The supplier drawing specifies a 4.50 mm reinforcement and at least 2.50 mm exposed contacts. The contact widths are 0.30 ± 0.03 mm for FFC or 0.35 ± 0.03 mm for FPC. [Aratas XF2M drawing, page 7](https://www.aratas.com/system/files/datasheet_pdf/G146-E1.pdf)
- Connect J61 pin n to adapter J1 pin n on all 40 contacts. Mark pin 1 at both tongues and specify contact faces on the sample drawing. Check the mapping and adjacent-contact isolation unpowered with a breakout or continuity fixture, then check the installed orientation. The two dual-sided sockets allow either contact face. Installed orientation still determines pin order.
- Specify 100 Ω differential for the actual DSI pairs 21/22, 27/28 and 24/25. Ask the supplier to confirm the stack, the reference and shield connections, and the impedance or TDR evidence for those specific pairs. Use a roughly 50 mm straight bench sample if it reaches across the open fixture with the supplier's minimum bend radius. The enclosed CAD route used a 23.23 mm tip-to-tip prototype. Agree the final length, stiffener lengths, bends and F1 clearance from a dry fit before ordering a final cable. [Folded route and prototype registration](../validation/camera-screen-fit/FIT.md)

The GCT 05-40-A-0050-A-4-06-4-G and 05-40-D-0050-A-4-06-4-G are order-one, 50 mm gold-contact candidates for unpowered alignment and continuity checks. Type A has contacts on the same face, and Type D has contacts on opposite faces. The catalog width tolerance is ±0.08 mm, wider than the XF2M specification. Measure the tongues before inserting either sample. GCT publishes no 100 Ω differential guarantee for these stock cables. A controlled-impedance cable meeting this project's tongue, pin mapping and fit requirements remains open. [GCT drawing](https://gct.co/files/drawings/gct-flat-flex-cable.pdf) · [Type A listing](https://www.digikey.com/en/products/detail/gct/05-40-A-0050-A-4-06-4-G/26775840) · [Type D listing](https://www.digikey.com/en/products/detail/gct/05-40-D-0050-A-4-06-4-G/26775984)

## Fit and prototype checks

[Open the offline 3D fit viewer](../validation/camera-screen-fit/popcalc-camera-screen-fit.html). The modeled panel face is 9.40 mm above the main board’s front copper. The thin adapter sits with its top at +3.65 mm and its underside at +2.85 mm. The proposed left fold enters J2 at about +4.50 mm. The model gives 0.30 mm adapter-to-MCU clearance and 1.23 mm from the closed socket envelope to the rear of the maximum-thickness screen. The screen is at least 3.07 mm clear of the modeled camera over its 8 mm travel. The modeled host ribbon crosses F1 and projects beneath the SW2, SW3 and SW26 keycap envelopes. The clearance prototype rotates F1 and provides a relieved key actuator while preserving the Omron host fold. [Revised fit check and prototype](../validation/camera-screen-fit/FIT.md)

Both projects passed KiCad 10.0.5 ERC, DRC, connectivity and schematic parity. The adapter has two internal ground planes. The three DSI pairs each have less than 0.01 mm copper length mismatch within the pair. Use the routed widths and gap ranges for the adapter’s impedance review. [Current adapter fabrication callouts](../fabrication/rev1-20261129-single-sided/RELEASE.md#fabrication-quote)

The first dry fit needs the real panel flex and socket to check seating, bend radius and latch access. Fit a support that holds the adapter clear of the MCU under tolerance and handling loads, and confirm host cable slack and first-row key travel. Before switching on the backlight, verify VCI, IOVCC, reset and polarity. Firmware must use the new panel’s two-lane ST7701S initialization and landscape orientation. [Focus LCDs initialization example](https://focuslcds.com/wp-content/uploads/Code/E30RA-I-MS550-N-2LANE-MIPI-CODE.txt)

Use the Gerbers, assembly files and factory callouts in the [current Rev1 first-article release](../fabrication/rev1-20261129-single-sided/RELEASE.md).
