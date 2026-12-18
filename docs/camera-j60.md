# Direct camera interconnect · Fusion V72

[Mainboard](../hardware/popcalc.kicad_pro) · [Assembled flex](../hardware/camera-interconnect/camera-flex/camera-flex.kicad_pro) · [Pin and length checks](../hardware/camera-interconnect/checks/chain.json) · [Motion screen](../hardware/camera-interconnect/checks/fusion-fit.json)

One rolling FPC plugs into motherboard J60. Its reinforced moving end carries J2, which accepts the original Waveshare 20869 tail directly. Omit the old coupler PCB, both HFW sockets and the solder-tail bridge. The V70 cable cannot be used with this carriage.

## Two separate assembly jobs

| Assembly | Socket | Placement in the KiCad front view |
|---|---|---|
| Mainboard | J60 [GUOCONN 0510-GX-15PWB-GF-RB](https://jlcpcb.com/partdetail/GUOCONN-0510_GX_15PWB_GFRB/C52722651) | X109.600 Y69.580 mm, 0°, mouth toward keys |
| Rolling FPC | J2 [Hong Cheng HC-FPC-1.0-15P-FHH20](https://jlcpcb.com/partdetail/HongCheng-HC_FPC_1_0_15PFHH20/C49166884) | X111.700 Y95.057342 mm, 0°, mouth toward wide end |

Keep the flex job separate from the 236-placement Economic motherboard. Its only placement is J2. Flex J1 is an integral 0.50 mm tongue with no paste, BOM or placement entry. On 18 December the JLC listing for C49166884 showed Extended, smtWeld, 1,025 available for presale and a 45-piece pre-purchase minimum. Request a panel, fixture, allocation and setup quote before committing. Neither the pre-purchase minimum nor that inventory establishes the quantity required by an assembly order.

J2 uses 15 lands 0.50 × 1.50 mm at 1 mm pitch and two 1.50 × 2.50 mm mounting pads at ±9.20 mm. Confirm the 0.30 ± 0.03 mm mating thickness, 16.05 mm nominal tongue width, exposed conductor geometry and insertion depth against the actual OEM tongue and manufacturer drawing on the JLC listing. The CAD proxy uses a 2.10 mm insertion allowance. Do not reuse the HFW insertion gauge.

## Electrical orientation

The flat KiCad layout faces the populated side. J1 pin 1 is on the right and J2 pin 1 on the left. Install J1 with exposed copper toward the motherboard in the dual-contact J60. The half turn brings J2 above the stiffener, facing the screen. Check the physical orientation with a numbered fixture before power.

| J60 and flex J1 | Signal | Flex J2 and OEM camera |
|---|---|---|
| 1 | Switched CAM_3V3 | 15 |
| 2, 3 | SDA, SCL | 14, 13 |
| 4 | NC at motherboard. Tied to column 1 under the FPC reinforcement | 12 |
| 5 | CAM_ENABLE | 11 |
| 6, 9, 12, 15 | Ground | 10, 7, 4, 1 |
| 7, 8 | Clock +, − | 9, 8 |
| 10, 11 | D1 +, − | 6, 5 |
| 13, 14 | D0 +, − | 3, 2 |

**Mainboard J60 pin 12 is ground.** The power link for camera pin 12 is on the flex only. Confirm pin 12 function for the actual module revision.

## Flex specification for review

- Nominal developed length 37.807 mm. Quote 0.11 mm finished, two-layer adhesive-less PI, 12 µm dynamic-grade copper, no shielding film. Confirm rolled-annealed copper, coverlay openings, bend life and impedance with the supplier.
- Rear PI under the first 2.50 mm of the tongue. Finish the mating end to 0.30 ± 0.03 mm including adhesives and plating. See Cmts.User. Confirm setback, corners and thickness on a sample.
- Rear 0.40 mm FR-4 backing under the last 15 mm only. See Dwgs.User. The backing follows the 18.4 mm saddle and 20.6 mm socket end. Target total 0.51 mm and verify the actual bond line. Regular 0.30/0.55 mm plated vias are confined to the reinforced head. Review both local reinforcements with the assembler.
- Rolling neck 4.10 mm, neutral bend radius 2.168 mm. At full travel the lower tangent is 0.20 mm from the shoulder. Check travel stops, tolerances, coverlay and fatigue at both transitions.
- The straight CSI runs use 0.110 mm tracks with 0.150 mm pair gap over a 45° ground grid of 0.20 mm lines and 0.50 mm spaces. The neck provides 0.170 mm nominal clearance to the coplanar ground guards. Spacing varies at fan-outs and bends. [JLC's reference](https://jlcpcb.com/help/article/fpc-impedance-trace-width-spacing) targets 100 Ω with approximately ±20% tolerance and no FPC impedance test. Require a stack-specific review and physical evidence. See [flex capabilities](https://jlcpcb.com/capabilities/flex-pcb-capabilities/) and [assembly options](https://jlcpcb.com/capabilities/pcb-assembly-capabilities).

## Checks and first fit

KiCad 10.0.5 native refill, full DRC including parity, and ERC reported zero findings and zero ignored checks. Mainboard hash matches its previous passing check. The [chain checker](../hardware/camera-interconnect/check_chain.py) verifies all 15 columns, J2 paste and segment sums.

| CSI pair | Host skew mm | Flex skew mm | Total P / N mm | Total skew mm |
|---|---:|---:|---:|---:|
| D0 | 0.1574 | 0.1605 | 72.2666 / 72.2697 | 0.0031 |
| D1 | 0.2071 | 0.2032 | 72.0368 / 72.0329 | 0.0039 |
| Clock | 0.0341 | 0.0326 | 72.3950 / 72.3935 | 0.0015 |

Six drawn lengths span 0.3621 mm. These sums omit barrels, contacts, OEM tail and propagation differences. They cannot certify timing.

Fusion V72 retains the revised saddle as a single solid. The cable and socket have 20 fully constrained sketches. The motion screen found zero unintended intersections across 17 nominal positions. The j60Stroke parameter drives the cable study only and is parked at zero. The carriage was translated separately for the screen.

Print the [V72 camera saddle](../hardware/camera-interconnect/Camera-saddle-V72.stl) for a dry fit. Install the factory tail and close J2 before mounting the display. The open latch needs approximately 3.1 mm above the flex and will not clear the installed screen. With the latch closed, nominal screen clearance is 0.33 mm before tolerance and solder. Verify saddle insertion under the tabs, strain retention, actual tail length and the full stroke by hand. Test stationary video before powered cycling. No physical or production qualification is implied.
