# pop!calc Rev1 compact-power PCB — battery-flip fabrication release package

12 November 2026 · KiCad 10.0.5 · board revision 1.0 compact power · battery connector on B.Cu

Board SHA-256:
`83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

This package supersedes `hardware/fabrication/rev1-20261111/` and the
single-sided `hardware/fabrication/rev1-20261112/` package. Both remain as
history but do not match the current copper or placement.

## Release scope

This package is ready for **bare-board fabrication review and quotation**, and it
includes a mapped turnkey assembly package. The board is **double-sided SMT**:
231 SMD footprints on F.Cu and the battery connector J2 on B.Cu. It has all 49
keys and 3D models on all 232 physical footprints.

- 177 of 232 placed references have LCSC part numbers.
- 55 references are four explicit consignment lines.
- DRC and schematic ERC are both clean.
- The compact U4/L1 and U9/L2 power stages are adopted.
- J2 is on the bottom side; D50 (exam-mode LED) remains on the top side.

A zipped copy is at
`hardware/fabrication/popcalc-rev1-20261112-battflip-fabrication.zip`; its SHA-256 is in
`hardware/fabrication/popcalc-rev1-20261112-battflip-fabrication.zip.sha256`. The
unzipped package includes `SHA256SUMS.txt` for per-file integrity checking.

## Board and stack

| Item | Value |
|---|---|
| Outline | 85.05 × 163.75 mm, closed routed outline with camera cutout and three r=1.1 mm guide holes |
| Layers | 4 |
| Finished thickness | 1.0192 mm encoded (JLCPCB 1.0 mm class) |
| Stack | JLC04101H-3313: F.Cu 0.035 / 3313 0.0994 / In1 0.0152 / core 0.700 / In2 0.0152 / 3313 0.0994 / B.Cu 0.035 mm |
| Copper | 1 oz outer / 0.5 oz inner |
| Surface finish | ENIG |
| Solder mask / legend | Green / white (order options; not stored in the board) |
| Min track width | 0.1191 mm (207 impedance/control segments); 0.2 mm general |
| Min clearance | 0.2 mm; 0.15 mm local U4 pad-pair rule |
| Vias | 565 through, 0.50 mm diameter / 0.30 mm drill, 0.10 mm annular ring |
| Min drill | 0.30 mm |
| SMT side | Double-sided: 231 SMD on F.Cu + 1 SMD on B.Cu (J2) |

## Battery connector J2

J2 (`BM03B-ADHSS-GAN-ETB(HF)`) was moved from F.Cu at (61.0, 83.0) to B.Cu at
**(63.5, 87.0) mm, rotation 0** — 2.5 mm right and 4 mm down. The move was
necessary because the original back-side location is crossed by the C6 UART,
flash, motor-limit and P4-enable traces, and an in-place flip was not buildable.

The three battery nets were locally rerouted:

- `PACK_CONN_P`: pad 1 (63.5, 88.3) to the existing B.Cu node at (65.259, 84.58).
- `PACK_NTC`: pad 3 (63.5, 85.7) via (63.8, 84.5) to (63.217, 82.922).
- `GND`: pad 2 (63.5, 87.0) via (62.6, 87.0) and (62.6, 84.4) to the GND via at (62.904, 83.968).

The old F.Cu J2 stubs and the obsolete B.Cu `PACK_CONN_P` horizontal were
removed, and the zones were refilled. DRC reports 0 violations and 0
unconnected pads, so all three pads are connected.

**Pin order and harness:** the side change mirrors the connector pin order as
seen from the mating side. Before plugging in a pack, verify the harness pinout
against the B.Cu pad order: pad 1 `PACK_CONN_P`, pad 2 `GND`, pad 3 `PACK_NTC`,
with pad 1 toward +Y (the lower edge in board coordinates). Confirm connector
access, insertion direction, strain relief and enclosure clearance on the
physical first article.

## Exam-mode LED D50

D50 is the exam-mode indicator (`/Exam mode/EXAM_LED_A`) and remains on **F.Cu
(the top side)** at (121.243, 120.559) mm, rotation 180°. It was not moved to
the top edge; the confirmed requirement is that it stays on the top side. The
light-pipe/visibility through the enclosure still needs a physical check.

## Files

| Path | Contents |
|---|---|
| `gerbers/` | F.Cu, In1.Cu, In2.Cu, B.Cu, F/B paste, F/B silk, F/B mask, Edge.Cuts, and `popcalc-job.gbrjob` |
| `drill/` | Separate PTH and NPTH Excellon files plus Gerber drill maps and drill report |
| `popcalc.ipc356` | IPC-D-356 bare-board netlist |
| `popcalc-cpl-both.csv` | Raw KiCad placement file for both sides, 232 rows (231 top + 1 bottom) |
| `popcalc-cpl-jlcpcb.csv` | JLCPCB-header CPL, 232 rows, with `Layer` Top/Bottom |
| `popcalc-kicad-bom.csv` | KiCad BOM, 245 rows (JP1 is an unpopulated copper jumper) |
| `popcalc-assembly-bom.csv` | Review BOM with original/selected MPN, LCSC number, assembly status and quantity; controlled order files are `popcalc-bom-jlcpcb.csv` + `popcalc-cpl-jlcpcb.csv` |
| `popcalc-bom-jlcpcb.csv` | JLCPCB BOM: 59 lines / 232 placed SMD refs; 177 refs mapped to LCSC C-numbers; four `CONSIGN` lines; test points and JP1 excluded |
| `popcalc-jlcpcb-sourcing.csv` | Per-MPN sourcing audit: original MPN, selected MPN, LCSC number, stock snapshot, status and notes; excluded copper features at the bottom |
| `popcalc-consignment-list.csv` | Four-line purchase list for the parts JLCPCB cannot source from its catalog |
| `JLCPCB_READINESS.md` | Assembly decision record, consignment list, substitutions and order procedure |
| `popcalc-production-bom.csv` | Authoritative one-row-per-reference production BOM |
| `popcalc-assembly-front.pdf` | Front assembly drawing (F.Fab, F.SilkS, Edge.Cuts) |
| `popcalc-assembly-back.pdf` | Back assembly drawing (B.Fab, B.SilkS, Edge.Cuts, mirrored) |
| `popcalc-board.step` | Board-only STEP for mechanical fit |
| `popcalc-board-with-models.step` | Board plus all 232 component models, for mechanical review |
| `ground-reference.json` | High-speed ground-reference audit; 19 net/side records, 0.000 mm unsupported |
| `board-stats.txt` | KiCad board statistics |
| `dfm-report.md` / `.json` | DFM checks and machine-readable results |
| `drc.json` / `drc.rpt` | Project DRC report (0 violations / 0 unconnected / 0 parity) |
| `erc.json` | Schematic ERC report (0 violations) |
| `RELEASE-WAIVERS.md` | Audit items requiring owner sign-off: power, DSI, USB/RF, LCSC sourcing, enclosure and J2 mechanics |
| `SHA256SUMS.txt` | SHA-256 checksums for every file in this package |

## Verification

- `kicad-cli pcb drc --severity-all --schematic-parity`: **0 violations, 0
  unconnected, 0 parity**.
- `kicad-cli sch erc`: **0 violations**.
- 246 footprints; 232 SMD (231 front + 1 back); 0 THT.
- 49-key layout, board outline and camera cutout preserved.
- Camera guide holes: (99.8, 41.25), (137.8, 30.60) and (137.8, 40.25) mm,
  r=1.1 mm; the topmost hole is 7.50 mm below the Y=23.10 mm top edge.
- Three optical fiducials: 1 mm F.Cu dots with 2 mm F.Mask openings at
  (60,30), (60,183) and (138,184) mm.
- 3D models: **232 / 232 physical footprints**. 164 exact KiCad library models,
  11 generic library envelopes, 56 generated envelopes and one official
  Waveshare STEP.
- Gerber, drill, IPC-D-356, CPL, BOM, front/back assembly PDFs, board STEP and
  board-plus-models STEP exports all completed.
- Full release audit: `hardware/validation/release-audit-20261112-battflip/audit.md`.

## Compact power and high-speed results

The U4/L1 buck-boost and U9/L2 backlight stages moved into the compact positions:

| Metric | Release board | Current board |
|---|---:|---:|
| U4–L1 centre | 28.09 mm | **4.50 mm** |
| REG_L1 / REG_L2 | 30.31 / 41.14 mm | **4.009 / 4.009 mm** |
| REG_FB | 74.78 mm | **3.405 mm** |
| U9–L2 centre | 80.0 mm | **4.918 mm** |
| U9–D51 centre | 37.2 mm | **3.757 mm** |
| BL_SW | 86.18 mm | **7.581 mm** |

U4 pad 14 connects to `/Power/REG_EN`, so the previous compact-stage enable-pad
blockage is resolved. DSI clock/data-0 skew is now **0.132 / 0.156 mm** (was
2.739 / 1.851 mm), within the 0.254 mm guideline. The RF trace is now **0.15 mm**
(~50 Ω on this stack) instead of 0.20 mm. The USB FS U1-to-ESD pair is
**0.155 mm** matched; the 6.826 mm total-net figure includes the Type-C fan-out
branches. The high-speed ground-reference audit covers 19 net/side records with
**0.000 mm** unsupported away from vias or the USB connector.

## Order conditions

1. Select **4 layers, 1.0 mm, JLC04101H-3313, 1 oz outer / 0.5 oz inner,
   impedance control, ENIG**. Confirm the 0.1191 mm / 0.2032 mm 100 Ω geometry
   against the current JLCPCB stack and request an impedance coupon. Do not
   accept a stack or width substitution without recalculating the pairs.
2. The 0.1191 mm outer-layer traces are above the 0.09 mm multilayer minimum
   but below the 5 mil default. Obtain the fabricator's written DFM acceptance
   before release.
3. The CPL uses KiCad's Y-up Gerber convention (Mid Y is negative because the
   board lies below the file origin). Upload `popcalc-cpl-jlcpcb.csv` with the
   Gerbers and confirm the placement overlay before assembly. If the fabricator
   previews the board vertically mirrored, negate the Mid Y column; do not
   change X or rotation.
4. Upload `popcalc-bom-jlcpcb.csv` and `popcalc-cpl-jlcpcb.csv`. The BOM has
   177 mapped references and four `CONSIGN` lines (SW1–SW52, D50, U1, J2).
   Set those four lines to *Consigned* in the JLCPCB BOM tool and ship the exact
   parts listed in `popcalc-consignment-list.csv`. Recheck every line in the JLC
   assembly viewer, especially the fifteen moved power-stage references.
5. Quote **two assembly sides**. The bottom side contains only J2, but it still
   requires bottom-side stencil/assembly tooling and a second placement pass.
   Confirm that JLCPCB accepts a single-placement bottom side with a consigned
   connector; if not, hand-solder J2 on the first article under the approved
   assembly procedure and record the deviation.
6. Confirm the J2 rotation and pinout in the JLC placement viewer against
   `popcalc-cpl-jlcpcb.csv` and the B.Cu pad order. The side change mirrors the
   connector pin order; a wrong rotation will reverse the pack polarity or swap
   `PACK_NTC`.
7. JP1 is an unpopulated copper jumper. Charging stays disabled. Do not power
   the board.
8. B.Paste/B.Silkscreen contain J2 only. Verify both sides in the fabricator's
   Gerber viewer before payment.

## Open qualifications — not closed by this package

- **Battery connector mechanics:** J2 access, insertion direction, harness
  pinout, strain relief and enclosure clearance need physical confirmation. The
  side change mirrors the pin order; the harness must be checked before the
  first pack is connected.
- **Power:** the compact layout is now within TI's loop-length guidance, but
  efficiency, ripple, thermal rise and load steps still need first-article
  measurement. The compact power draft was previously blocked by U4 EN access;
  that blockage is resolved.
- **High speed:** DSI clock/data-0 skew is within 0.254 mm, but both pairs still
  use short B.Cu crossings. Verify reference-plane continuity, eye and skew on
  the first articles. The USB FS U1-to-ESD pair is 0.155 mm matched; the
  6.826 mm total-net difference includes the Type-C fan-out branches. Verify
  enumeration and eye. The RF trace is 0.15 mm (~50 Ω); verify VSWR/range.
- **Mechanical:** SW53 moved 2.63 mm left to clear the front-side deployed Hall
  sensor. Re-check the enclosure/service opening, camera-cap seating, magnet
  retention, FFC bend and component heights in the full assembly.
- **Magnetic:** the TMAG5231 sensors are omnipolar and sense the field
  perpendicular to the package top. The magnet track is at X ≈ 99.75 mm with
  deployed/retracted centres Y = 26.05 / 34.05 mm. Trip/release margin, sensor
  height and stray-field immunity still need first-article measurement.
- **Assembly:** 177 of 232 references are mapped to LCSC part numbers; 55
  references are four consignment lines (SW1–SW52, D50, U1, J2). Ship the exact
  parts or approve the documented alternates, then recheck every line in the
  JLC assembly viewer before payment. J2 is now a bottom-side consignment line.
- **Product:** firmware, display, camera, motor, battery and charger
  qualification remain open. Do not power the board.
