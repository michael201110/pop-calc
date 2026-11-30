# Rev1 bench first article with front-side assembly

**Ready for a first-article quote with standard tented vias.** Use this Rev1 front-assembly package and its checksum for the main-board quote. Use the main PCB with the rigid Focus adapter on an open bench.

| Stage | Release gate |
|---|---|
| Bare-board first article | Get written CAM and stackup acceptance for these Gerbers and standard via tenting. Agree the impedance coupon plan and electrical test before authorising fabrication. |
| Assembled first article | Approve exact parts, consignment, overage, the front placement preview, and the J1 shield-stake solder process. Assemble one sample for bring-up. |
| Volume production | Hold pending fab test results and physical qualification of the assembled board and its interconnects. |

[Complete Rev1 main board package](../popcalc-rev1-20261129-single-sided-fabrication.zip) · [SHA-256 checksum](../popcalc-rev1-20261129-single-sided-fabrication.zip.sha256)

| Board | Gerbers | Assembly |
|---|---|---|
| Rev1 main | [Main Gerber ZIP](popcalc-main-gerbers.zip) | [BOM](main/assembly/popcalc-bom-jlcpcb.csv) · [Front CPL](main/assembly/popcalc-cpl-jlcpcb.csv) · [Sourcing](main/assembly/popcalc-sourcing.csv) · [Consignment](main/assembly/popcalc-consignment.csv) · [Front drawing](main/assembly/front.pdf) |
| Focus adapter | [Adapter Gerber ZIP](../rev1-20261125-pcb-audit/popcalc-focus-adapter-gerbers.zip) | [BOM](../rev1-20261125-pcb-audit/adapter/assembly/popcalc-focus-adapter-bom-jlcpcb.csv) · [CPL](../rev1-20261125-pcb-audit/adapter/assembly/popcalc-focus-adapter-cpl-jlcpcb.csv) · [Front drawing](../rev1-20261125-pcb-audit/adapter/assembly/front.pdf) |
| Speaker carrier | [Carrier Gerber ZIP](../rev1-20261125-pcb-audit/popcalc-speaker-carrier-gerbers.zip) | [Contact carrier and wiring](../../speaker-contact-carrier/README.md) |

## Fabrication quote

Use the released **Main Gerber ZIP** for upload. KiCad 10.0.5 reproduces all ten layers and the Gerber job with `--subtract-soldermask --check-zones` and the explicit release layer list. The board's plot presets generate extra drill symbols and omit silkscreen clipping. The checker runs the release recipe in a temporary folder and compares both drill files, all 231 placement rows and 1,492 IPC-D-356 feature records as well.

```powershell
python tools/check_first_article.py --kicad-cli kicad-cli
```

**Specify ordinary plated through vias with solder-mask tenting.** The U2 SYS_RAW drill is outside the solder land at **Gerber X +118.760 mm, Y −75.300 mm**. The exported mask check covers all 648 vias on both faces. Minimum drill-to-mask opening clearance is **0.110 mm**. [Via and drill evidence](main/check/via-mask-review.json)

Quote the main board at **85.00 × 163.70 mm, 1.00 mm nominal finished thickness, four-layer FR-4, ENIG, 1 oz outer copper and 0.5 oz inner copper**. Use JLC04101H-3313 or an agreed equivalent. The encoded KiCad stack sums to 0.9992 mm copper and dielectric, or 1.0192 mm with mask. Ask for the offered pressed stack, mask, finished copper and thickness tolerances.

Request **100 Ω differential for DSI and CSI, 90 Ω differential for USB FS and 50 Ω single-ended for RF**. Agree test structures, layer references and acceptance tolerances for the offered stack. Ask CAM to review the 0.1191 mm MIPI minimum widths, the copper-to-edge margin, U4's 0.15 mm copper gaps and its 0.130 mm front mask web. The main GND and +3V3 zones specify 0.0254 mm same-net thermal relief gaps and minimum fill width. Have CAM confirm the treatment of these fine features on the offered stack. Agree any CAM geometry changes before release. Request lot-specific coupon results and electrical test to the **1,492-record IPC-D-356**. The drill files contain 652 plated features including four slots and four unplated holes. [Current stackup and CAM notes](../../docs/pcb-stackup.md) · [Electrical test data](main/check/popcalc.ipc356) · [Drill report](main/check/drill-report.txt)

Quote the Focus adapter separately at **0.80 mm nominal, four-layer FR-4, ENIG**, with 1 oz outer copper, 0.5 oz inner copper and both inner layers as ground. Review 100 Ω differential on the adapter and its 40-way host cable. Use its separate 104-record electrical-test netlist. [Adapter test data](adapter/popcalc-focus-adapter.ipc356) · [Adapter pinout](../../focus-display-adapter/README.md) · [Straight host cable](../../focus-bench-cable/README.md)

| Focus adapter pair | Route | Copper width (mm) | Sampled edge gap (mm) |
|---|---|---:|---:|
| CLK | Front | 0.12 | 0.18–1.23 |
| Data 0 | Back with front launches | 0.12 back, 0.15 front | 0.33–2.00 on back |
| Data 1 | Front | 0.12 | 0.18–0.81 |

Review the released adapter Gerbers for the complete width, reference and gap profile through the fanouts and transitions.

## Assembly quote

The main board uses **one front stencil and 231 front placements**. The 61-line BOM has 174 catalog-mapped placements and 57 quote or consignment placements. Match the six lines below to the exact manufacturer parts. Confirm catalog stock, lot or revision as applicable, reel or tray orientation and required overage with the assembler.

| Designators | Qty per board | Exact part to approve |
|---|---:|---|
| SW1–SW52 | 52 | Panasonic EVP-0AFB65, 0.65 mm, 1.6 N |
| D50 | 1 | Kingbright APT1608SGC |
| U1 | 1 | Waveshare ESP32-P4-Module SKU28101, V1.1 board with 88 pads. The supplied flash images require ESP32-P4 v3.1–v3.99 and 16 MB flash. |
| J2 | 1 | JST BM03B-ADHSS-GAN-ETB(HF) |
| SW53 | 1 | C&K JS102011SABN, gold-contact variant |
| U401 | 1 | Winbond W25Q512JVEIM. Confirm programmable-QE variant and packing. |

Compare the assembler’s preview with the front drawing and pin-1 markings, especially U1, U4, U14, U401, J2, J61, J64 and both adapter sockets. Check D50 polarity, SW53 actuator orientation and the USB-C connector opening. The CPL contains native KiCad rotations. Approve the assembler's actual feeder mapping and keep U1 to one reflow cycle. [Module qualification](../../docs/module-qualification.md) · [Waveshare module assembly guidance](https://docs.waveshare.net/ESP32-P4-Module/)

C10 and C11 use Murata GRM21BC71E106KE11L (C109040), 10 µF, 25 V, X7S, 0805. This is the ±10% grade of the E11 family listed by TI for the TPS63070 input. Confirm assembly stock and keep the actual fitted part numbers with the first-article load-step results. [TI capacitor guidance](https://www.ti.com/lit/ds/symlink/tps63070.pdf#page=19) · [Murata catalogue part](https://www.lcsc.com/product-detail/C109040.html)

### J1 USB-C shield stakes

J1 uses the GCT USB4105-GF-A (C3020560) with nominal 0.95 mm stakes, ±0.15 mm. The front stencil includes two 1.00 × 2.10 mm and two 1.00 × 1.80 mm oval apertures over the four plated shield slots. The corresponding plated slot dimensions in the artwork are 0.60 × 1.70 mm and 0.60 × 1.40 mm. Ask the assembler to approve the pin-in-paste stencil thickness, printed paste volume and wetting on the actual 1.00 mm board stack, or agree a separate shield solder operation and its stencil instructions. Inspect all four joints and connector seating on the first sample before USB testing. [GCT drawing](../../rev1/proposals/phase27-usb/evidence/usb4105-manufacturer-drawing.pdf) · [C3020560 assembly listing](https://jlcpcb.com/partdetail/3542626-USB4105_GFA/C3020560) · [JLCPCB pin-in-paste guide](https://jlcpcb.com/blog/pin-in-paste-through-hole-reflow-stencil-guide)

## J2 and first-article acceptance

J2 is on the front at KiCad X 61.880 mm, Y 86.100 mm, rotation 0°. Pin 1 faces the display and the mated leads exit toward the left board edge. Check pack positive, ground and thermistor on the actual mate. The V7 thin-board fit model gives **0.015 mm nominal from each lead to the J2 header** and **0.410 mm to the sleeve and PCB edge** with 0.98 mm wire insulation diameter. Verify full latch seating, maximum lead and overmold dimensions, bend radius and strain relief on the physical assembly before qualifying the battery. [Battery pinout](../../docs/battery-selection.md) · [Harness model results](../../validation/single-sided-20261129/fit-battery-harness.json)

Bring up the first board at J3 from a current-limited regulated 3.3 V supply with JP3 on pins 2–3, the battery disconnected and JP1 open. The charger starts in 100 mA USB input mode. Verify SYS_RAW at TP9 separately before enabling the backlight or motor. Record rail and load-step results, boot, USB enumeration in both plug orientations, actual connector and cable continuity, display bring-up and J2 retention. Qualify the camera, Hall endpoints, speaker, battery and charging before signing off full operation. [Bench procedure](../../../docs/home-build.md) · [First-article acceptance guide](../../../docs/first-article-release.md)

## Release verification

KiCad 10.0.5 reports **0 ERC violations, 0 DRC violations, 0 unconnected items and 0 schematic parity differences** under the project checks. The new plots pass the drill-to-mask clearance check. The reviewed PCB and assembly records agree on all 231 front placements. The regenerated schematic netlist records the repository source and has the same components and nets as the audited export. [KiCad project](../../popcalc.kicad_pro) · [Schematic netlist](main/check/schematic-netlist.xml) · [Source hashes](main/check/release-source.json) · [ERC](main/check/erc.json) · [DRC and parity](main/check/drc.json)

The current artwork includes strengthened 3.3 V feeds, local regulator bypass capacitors and DSI ground returns. The quoted process and assembled performance still need confirmation. [PCB power and display evidence](../../validation/pcb-power-display-20261129/README.md)

The [first-unit PCB review](../../validation/first-unit-pcb-review-20261129/README.md) covers the reflow correction, power and complete interface checks. The [production audit](../../validation/production-audit-20261129/README.md) records the earlier package.
