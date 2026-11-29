# Rev1 bench first article with front-side assembly

Use the Rev1 main PCB with the rigid Focus adapter for open-bench bring-up. The main board has 231 assembly placements on the front. The nominal 1.00 mm four-layer FR-4, ENIG stack and the display, camera, key and USB connector datums follow the audited Rev1 board. [Stackup and impedance details](../rev1-20261125-pcb-audit/RELEASE.md)

[Complete Rev1 main board package](../popcalc-rev1-20261129-single-sided-fabrication.zip)

| Board | Gerbers | Assembly |
|---|---|---|
| Rev1 main | [Main Gerber ZIP](popcalc-main-gerbers.zip) | [BOM](main/assembly/popcalc-bom-jlcpcb.csv) · [Front-only CPL](main/assembly/popcalc-cpl-jlcpcb.csv) · [Consignment](main/assembly/popcalc-consignment.csv) · [Front drawing](main/assembly/front.pdf) |
| Focus adapter | [Adapter Gerber ZIP](../rev1-20261125-pcb-audit/popcalc-focus-adapter-gerbers.zip) | [BOM](../rev1-20261125-pcb-audit/adapter/assembly/popcalc-focus-adapter-bom-jlcpcb.csv) · [CPL](../rev1-20261125-pcb-audit/adapter/assembly/popcalc-focus-adapter-cpl-jlcpcb.csv) |
| Speaker carrier | [Carrier Gerber ZIP](../rev1-20261125-pcb-audit/popcalc-speaker-carrier-gerbers.zip) | [Contact carrier and wiring](../../speaker-contact-carrier/README.md) |

J2 is front-mounted at KiCad X 61.880 mm, Y 86.100 mm. Pin 1 is toward the display and the mated leads exit toward the left board edge. Verify the three positions against the wiring map on the actual cable. The connector-to-fuse feed is 0.60 mm wide. [Battery pinout](../../docs/battery-selection.md) · [Placement and routing delta](main/check/placement-delta.json)

The [KiCad project](../../popcalc.kicad_pro) enforces front-side footprint placement. Review the [DRC report](main/check/drc.json), [ERC report](main/check/erc.json) and [bare-board test netlist](main/check/popcalc.ipc356) before placing a first-article order.

Use the [corrected electrical test netlist for the Focus adapter](adapter/popcalc-focus-adapter.ipc356) with the adapter artwork linked above.

The latest artwork strengthens the J1 D+ junction and the U8 pin 5 feed. Both changes passed the whole-board copper-width screen. [PCB reliability evidence](../../validation/pcb-hardening-20261129/README.md)

The 3.3 V bench and onboard regulator feeds use wider copper on the latest main board. The resistive drop is about 85 mV and 165–171 mV per amp, respectively, before connector, shunt and return-path losses. Include the high-speed stackup notes with the fabrication quote. [PCB order checks and quote details](../../validation/pcb-order-check-20261129/README.md)

Use the [bench procedure](../../../docs/home-build.md) for inspection and initial rail checks. Battery and charge qualification, display operation and camera motion require an assembled sample.
