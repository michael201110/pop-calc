# pop!calc Focus and speaker fabrication archive
25 November 2026

**Superseded main-board revision.** Use the [29 November Rev1 front-assembly release](../rev1-20261129-single-sided/RELEASE.md) for new orders and the placement preview. The current board has 231 front placements, including J2. The release is in `hardware/fabrication/rev1-20261129-single-sided`.

This archive records the original Focus E30RA-I-MS550-N adapter and Seltech speaker update. The main board included the I²S amplifier and J64 output. The old Newhaven Gerbers and BOM remain in their dated archives.

## Fabrication files

| Board | Gerber upload ZIP | Finished board | Assembly |
|---|---|---|---|
| Archived main | [popcalc-main-gerbers.zip](popcalc-main-gerbers.zip) | 85.00 × 163.70 mm, four-layer FR-4, 1.00 mm, ENIG | 234 SMT references, 233 top and J2 on the rear |
| Focus adapter | [popcalc-focus-adapter-gerbers.zip](popcalc-focus-adapter-gerbers.zip) | 30.20 × 33.80 mm, four-layer FR-4, 0.80 mm, ENIG | Eight SMT references, all top |
| Speaker carrier | [popcalc-speaker-carrier-gerbers.zip](popcalc-speaker-carrier-gerbers.zip) | 16.30 × 5.25 mm, two-layer FR-4, 0.60 mm, ENIG | Hand-wired spring contact board, no drills or stencil |

The layout plot uses the full routed profile. The Gerber Job extents include the 0.05 mm outline stroke. The archived main has 636 plated drill features including four slots, plus four unplated holes. The adapter has 24 plated holes. The archived specifications required ENIG for all three boards.

The archived main specified JLC04101H-3313 or an equivalent controlled-impedance stack with 1 oz outer and 0.5 oz inner copper. The target is 100 Ω differential for DSI and CSI, 90 Ω differential for USB FS, and 50 Ω for the RF feed. The KiCad nominal of 1.0192 mm includes the individual copper, dielectric and mask thicknesses. The 29 November release gives the current main-board quote and coupon requirements.

For the adapter, quote a symmetric 0.8 mm four-layer stack with 1 oz outer copper and 0.5 oz inner copper. L2 and L3 are ground. Ask the fab to review the routed DSI geometry below for 100 Ω differential. Use an impedance-controlled 40-way host cable with the same 100 Ω target. [Stackup examples](https://cart.jlcpcb.com/client/template/placeOrder/impedance.html) · [JLCPCB impedance guide](https://jlcpcb.com/help/article/user-guide-to-the-jlcpcb-impedance-calculator)

| Adapter pair | Routing | Trace width | Copper length per leg | Approximate sampled edge gap |
|---|---|---:|---:|---|
| CLK | Front | 0.12 mm | 15.209 mm | 0.18–1.23 mm, median 0.28 mm |
| Data 0 | Back with front launches, two transitions per leg | 0.12 mm back, 0.15 mm front | 15.111 mm | 0.33–2.00 mm back, median 0.62 mm. Front median 0.35 mm |
| Data 1 | Front | 0.12 mm | 17.155 mm | 0.18–0.81 mm, median 0.28 mm |

Lengths exclude the vertical via barrels. Gaps include fanouts and tuning sections. The fab needs the actual Gerbers for this review. Confirm the link on the first unit with the folded cable installed.

Keep the carrier's notch routed and both contact lands flat and exposed. The nominal 0.60 mm carrier will require an adjustable support height with a thin-board tolerance around ±0.10 mm. See the [carrier installation drawing](carrier/assembly/front.pdf) and [carrier source and fit notes](../../speaker-contact-carrier/README.md). [JLCPCB fabrication capabilities](https://jlcpcb.com/capabilities/Capabilities?type=1)

## Assembly

- **Archived main** [BOM](main/assembly/popcalc-bom-jlcpcb.csv) · [Placement](main/assembly/popcalc-cpl-jlcpcb.csv) · [Consignment](main/assembly/popcalc-consignment.csv) · [Top](main/assembly/front.pdf) · [Bottom, viewed from below](main/assembly/back.pdf)
- **Adapter** [BOM](adapter/assembly/popcalc-focus-adapter-bom-jlcpcb.csv) · [Placement](adapter/assembly/popcalc-focus-adapter-cpl-jlcpcb.csv) · [Top](adapter/assembly/front.pdf)

The archived main assembly BOM has 61 lines. There are LCSC part numbers for 179 of 234 placements. The other 55 parts are on four consignment lines: SW1–SW52, D50, U1 and J2. The consignment list records the manufacturer part numbers for this revision. The adapter BOM has seven lines and eight catalog placements. The two boards have separate BOMs and placement files.

The main BOM sets R94 to 11.3 Ω ±1% for about 18.1 mA. It includes U14, C67, C68 and J64. The Focus adapter cable uses J61 pin n to adapter J1 pin n. The panel slots into adapter J2. For new builds, follow the 29 November release's placement and pin-1 checks, including both adapter sockets. The CSV rotations are the native KiCad rotations. Successful catalog mapping confirms the part identity. Availability and feeder rotations are confirmed in the assembler's order workflow. [JLCPCB KiCad assembly file guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad)

## Verification and first article

All three boards passed KiCad 10.0.5 schematic ERC, layout DRC, connectivity and schematic parity. The main and adapter assembly BOM and placement reference sets match exactly. The check folders contain the native reports, source SHA-256, netlist and drill summary. The amplifier STEP uses a 3.00 × 3.00 × 0.75 mm dimensional envelope. Consult the actual socket drawings for mechanical decisions.

Before volume build, check one complete board set. With the battery, USB, display and camera disconnected, inspect for shorts and verify assembly and connector orientation. Keep JP1 open during controlled bench bring-up. Check the main supply, USB and RF, then verify the adapter rails, reset, LED polarity and the Focus initialization on the actual panel. Check speaker spring continuity through fitting and the two Hall endpoints with the speaker installed and playing. Qualify battery and charging separately before enabling them. [Power qualification](../../docs/power-qualification.md) · [Focus pinout and fit](../../focus-display-adapter/README.md) · [Speaker wiring and test](../../docs/speaker-prototype.md)
