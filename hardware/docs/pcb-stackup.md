# Rev1 front-assembly PCB stackup

The Rev1 first-article artwork specifies an **85.00 × 163.70 mm, four-layer FR-4 board in the nominal 1.00 mm class**, with ENIG, 1 oz outer copper, 0.5 oz inner copper and front-side SMT. KiCad has dielectric constraints enabled. Use the released artwork for CAM review. [Rev1 release](../fabrication/rev1-20261129-single-sided/RELEASE.md) · [Native KiCad board](../popcalc.kicad_pcb)

## Native stack

| Entry, front to back | Thickness (mm) | Native material or use |
|---|---:|---|
| F.Mask | 0.0100 | Solder mask |
| F.Cu | 0.0350 | Components and routing |
| Prepreg | 0.0994 | FR-4, Dk 4.1 |
| In1.Cu | 0.0152 | Principal ground reference |
| Core | 0.7000 | FR-4, Dk 4.6 |
| In2.Cu | 0.0152 | Power distribution and local ground references |
| Prepreg | 0.0994 | FR-4, Dk 4.1 |
| B.Cu | 0.0350 | Routing |
| B.Mask | 0.0100 | Solder mask |
| Copper and dielectric | **0.9992** | |
| Total with mask | **1.0192** | KiCad nominal sum |

The quoted finished thickness is the fabricator’s **1.00 mm class** and its stated tolerance. The encoded stack matches the published 3313 layer dimensions. The board uses a nominal loss tangent of 0.02. Request the actual pressed dielectrics, laminate Dk and Df at the modeling frequency, finished copper including plating, solder mask thickness and finished board thickness range. Use the quoted maximum thickness to check fixture and enclosure fit. [JLCPCB stack examples](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) · [JLCPCB impedance guide](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)

## CAM and electrical test

| Net group | Impedance target | Geometry to review |
|---|---:|---|
| Display DSI and camera CSI | 100 Ω differential | Fabrication-scale cross sections of the routed pairs, including 0.1191 mm minimum widths, wider 0.150 mm DSI sections, layer transitions and local references |
| USB FS | 90 Ω differential | 0.1537 mm minimum width, 0.2032 mm nominal trunk edge gap |
| RF antenna feed | 50 Ω single-ended | Actual routed feed and its adjacent ground |

The 0.150 mm DSI sections modeled at 97–104 Ω on the nominal stack. Ask the fab to confirm acceptable trace geometry on the offered stack and agree the test coupon geometry and tolerances at quote. Obtain the coupon impedance results and bare-board electrical test result for the delivered lot. The panel, camera and USB links require separate assembled testing. [Board-specific power and signal analysis](../validation/pcb-power-display-20261129/README.md) · [Espressif PCB design guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html)

Review the 0.30 mm via drills, the four plated slots, four unplated holes, tenting and solder-mask registration on the actual Gerbers and drill files. U4 is fitted on the front using the TPS63070 RNM0015A footprint. Its scoped 0.15 mm spacing applies between pad 10 and pads 9 and 11. Ask CAM and assembly to review the copper, mask and paste at these pads. The default routed copper-to-edge rule is 0.25 mm. [KiCad rules](../popcalc.kicad_dru) · [TI TPS63070 package drawing](https://www.ti.com/lit/ds/symlink/tps63070.pdf) · [Drill summary](../fabrication/rev1-20261129-single-sided/main/check/drill-report.txt)

The U2 SYS_RAW plated via at Gerber X +119.040 mm, Y −74.760 mm requires selective epoxy fill, planarization and copper capping before ENIG. Keep the signed treatment and mask evidence with the lot. [U2 via location](../fabrication/rev1-20261129-single-sided/main/check/U2-via-fill.png)

The nominal board passed KiCad DRC and schematic parity. The width screen scales track widths while holding pads, vias, fills and the outline fixed. At 120% width it reports 506 clearance, 24 keepout, 4 copper-to-edge and 44 differential-gap findings. At 75% it reports 199 width findings and two dangling tips, with zero connectivity breaks or shorts in either case. Have CAM review etch and registration margin, particularly the narrow MIPI runs, U4 pad spacing and the four widened B.Cu feed segments near the left profile. The screen is a sensitivity check. [Width-screen data](../fabrication/rev1-20261129-single-sided/main/check/manufacturability.json)

Record the fab's offered stack, CAM disposition, electrical test and coupon results against the package revision and delivered lot. Stack confirmation and measurements are pending.
