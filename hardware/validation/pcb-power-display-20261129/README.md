# PCB power and display review

Both production KiCad main boards use this revision. Use the [Rev1 bench package](../../fabrication/rev1-20261129-single-sided/RELEASE.md) for a first assembled sample with the rigid Focus display adapter. Use the [thin handheld package](../../fabrication/thin-main-first-article/README.md) for the passive display and camera interconnects. Each package contains the matching Gerbers, drills, assembly data and bare-board test netlist.

## 3.3 V and regulator layout

New copper paths share current with the existing feeds between J3 and JP3 and between U4 and JP3. JP3 still selects the source with one shunt. The table uses a resistive network of the actual trace widths, lengths, plated barrels and connected pads at 20 °C.

| Copper feed | Previous | Revised | Drop at 1.753 A |
|---|---:|---:|---:|
| J3 bench input to JP3 | 85–86 mΩ | 25–26 mΩ | ~44–45 mV |
| U4 regulator to JP3 | 163–169 mΩ | 35–36 mΩ | ~62–63 mV |

With 70 °C copper and a sensitivity case of 85% nominal thickness, the revised U4 feed drops about 88 mV at the same assumed load. The model excludes shunt contacts, the return path, the load-side plane and transient response. J3 is rated 2 A with the specified 28 AWG terminated harness. Use a current-limited 3.3 V supply for first boot, with batteries and peripherals disconnected and JP1 open. Measure the rail at TP13 near the initial boot. For the regulator test, capture VOUT at C13 and the system rail at TP13. [DC network results](dc-results.json) · [JST ACH specification](https://www.jst-mfg.com/product/pdf/eng/eACH.pdf) · [Bring-up and safety sequence](../../docs/power-qualification.md)

C14–C16 and the small C17 bypass now sit beside the regulator at the board's right edge. C13 remains at its original local site. The revised copper routes from U4 to C14–C16 are 7.9–13.5 mm, down from about 40–51 mm. The C17 path is 4.3 mm. The effective capacitance and stability need measurement under load. The four moved capacitors use the same exact BOM parts. Maximum case and solder envelopes clear the V7 sleeve during straight insertion, and the closest installed clearance to a moving key stem is 2.02 mm. The archived Fusion assembly is the registration reference for the earlier placement. The updated capacitor positions and clearance evidence are in this release. [New position and fit checks](cap-fit.json) · [TI regulator layout guidance](https://www.ti.com/lit/ds/symlink/tps63070.pdf) · [Murata 0805 capacitor](https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM21BC81C226ME44L%22%5D&partnumbers=%5B%22GRM21BC81C226ME44%22%5D) · [Taiyo Yuden 0603 bypass](https://ds.yuden.co.jp/TYCOMPAS/ut/detail?pn=MSAST168BB5106MTNA01&u=M)

## Display and assembly

- The six display signal traces retain their centerlines, layer transitions and pad connections. Loosely coupled lengths use up to 0.150 mm copper. Representative isolated sections model at 97–104 Ω with 0.150 mm width, compared with 108–115 Ω at 0.120 mm on the same ideal-plane model. This comparison covers cross sections. The complete signal path includes the module, the connector fanouts and either the rigid adapter or the handheld flex. [Cross-section results](dsi-width-screen.json)
- Three added ground vias shorten the return distance for five DSI data transitions. Those distances went from 1.13–1.64 mm to 0.73–0.92 mm. Wider traces and new vias preserve the sampled adjacent ground coverage for DSI, CSI, USB and RF. Quote the board with its actual fanouts and request the fabricator’s impedance review on the offered construction. [Signal and return data](signal-proof.json) · [Published 3313 stack](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html)
- The board-to-panel audit followed all six DSI signal polarities through the native main board and the associated interconnect. The bench ribbon maps all 40 contacts by number. The adapter and handheld flex have their own rail and reset paths. Check physical flex orientation and run panel bring-up on the first assembly. [Pin-path audit](pin-paths.json) · [Focus panel specification](https://focuslcds.com/wp-content/uploads/2025/09/E30RA-I-MS550-N_Spec.pdf)
- Both main boards pass nominal KiCad DRC, connectivity, schematic parity and ERC. The 75% and 120% trace-width screens report zero opens or shorts. Footprint positions differ for four capacitors, and the drill artwork includes 17 new 0.30 mm tented vias per board. The stencil and all 231 Rev1 or 236 thin machine placements are on the front.

## Before authorising the first assembly

Quote the 1.00 mm four-layer FR-4 ENIG stack with 1 oz outer and 0.5 oz inner copper. Request 90 Ω USB FS, 100 Ω MIPI and 50 Ω RF impedance review, and bare-board electrical testing with the released IPC-D-356. Approve the assembly preview with the exact U1 module version, connector orientations and current parts availability. Rev1 uses the rigid Focus adapter for open-bench screen testing. [Gerbers and first-article instructions](../../fabrication/rev1-20261129-single-sided/RELEASE.md) · [Fabricator guide](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)

First-article acceptance requires successful boot and USB enumeration in both plug orientations, a stable 3.3 V rail during load steps, and a working display with the intended interconnect. Use the exact pack and separate battery and charge qualification for portable operation. [Home build and test sequence](../../../docs/home-build.md) · [Thin portable power requirements](../../docs/slim-portable-power.md)
