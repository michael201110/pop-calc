# pop!calc Rev1 main PCB — fabrication release package

11 November 2026 · KiCad 10.0.5 · board revision 1.0
Board SHA-256: `0ffdc09763348108d9c1152441431a0548f363ce2629e9b9fbb9db13757d0dde`

## Release scope

This package is ready for **bare-board fabrication review and quotation**, and it
now includes a mapped turnkey assembly package: 177 of the 232 placed references
have LCSC part numbers, and the remaining 55 references are four explicit
consignment lines. The board is single-sided SMT (0 components on B.Cu). The
assembly BOM/CPL and sourcing audit are in this folder; see
`JLCPCB_READINESS.md`.

A zipped copy is at
`hardware/fabrication/popcalc-rev1-20261111-fabrication.zip`; its SHA-256 is in
`hardware/fabrication/popcalc-rev1-20261111-fabrication.zip.sha256`. The
unzipped package includes `SHA256SUMS.txt` for per-file integrity checking.

## Board and stack

| Item | Value |
|---|---|
| Outline | 85.05 × 163.75 mm, closed routed outline with camera cutout |
| Layers | 4 |
| Finished thickness | 1.0192 mm encoded (JLCPCB 1.0 mm class) |
| Stack | JLC04101H-3313: F.Cu 0.035 / 3313 0.0994 / In1 0.0152 / core 0.700 / In2 0.0152 / 3313 0.0994 / B.Cu 0.035 mm |
| Copper | 1 oz outer / 0.5 oz inner |
| Surface finish | ENIG |
| Solder mask / legend | Green / white (order options; not stored in the board) |
| Min track width | 0.1191 mm (143 impedance-controlled segments); 0.2 mm general |
| Min clearance | 0.2 mm; 0.15 mm local U4 pad-pair rule |
| Vias | 478 through, 0.50 mm diameter / 0.30 mm drill, 0.10 mm annular ring |
| Min drill | 0.30 mm |
| SMT side | Front only: 232 SMD footprints, 0 on B.Cu |

## Files

| Path | Contents |
|---|---|
| `gerbers/` | F.Cu, In1.Cu, In2.Cu, B.Cu, F/B paste, F/B silk, F/B mask, Edge.Cuts, and `popcalc-job.gbrjob` |
| `drill/` | Separate PTH and NPTH Excellon files plus Gerber drill maps |
| `popcalc.ipc356` | IPC-D-356 bare-board netlist |
| `popcalc-cpl-front.csv` | Raw KiCad front-side SMD placement file, 232 rows |
| `popcalc-cpl-jlcpcb.csv` | JLCPCB-header CPL (Designator/Comment/Footprint/Mid X/Mid Y/Rotation/Layer) |
| `popcalc-kicad-bom.csv` | KiCad BOM, 245 rows (JP1 is an unpopulated copper jumper) |
| `popcalc-assembly-bom.csv` | Grouped review BOM, MPN + sourcing gate |
| `popcalc-bom-jlcpcb.csv` | JLCPCB BOM: 59 lines / 232 placed SMD refs; 177 refs mapped to LCSC C-numbers; four `CONSIGN` lines; test points and JP1 excluded |
| `popcalc-jlcpcb-sourcing.csv` | Per-MPN sourcing audit: original MPN, selected MPN, LCSC number, stock snapshot, status and notes; excluded copper features at the bottom |
| `popcalc-consignment-list.csv` | Four-line purchase list for the parts JLCPCB cannot source from its catalog |
| `JLCPCB_READINESS.md` | Assembly decision record, consignment list, substitutions and order procedure |
| `popcalc-production-bom.csv` | Authoritative one-row-per-reference production BOM |
| `popcalc-assembly-front.pdf` | Front assembly drawing (F.Fab, F.SilkS, Edge.Cuts) |
| `popcalc-board.step` | Board-only STEP for mechanical fit |
| `board-stats.txt` | KiCad board statistics |
| `dfm-report.md` / `.json` | DFM checks and machine-readable results |
| `drc.json` | Project DRC report (0 violations / 0 unconnected / 0 parity) |
| `RELEASE-WAIVERS.md` | Audit items requiring owner sign-off: power loops, DSI skew, USB/RF, LCSC sourcing, enclosure |
| `SHA256SUMS.txt` | SHA-256 checksums for every file in this package |

## Verification

- `kicad-cli pcb drc --severity-all`: **0 violations, 0 unconnected, 0 parity**.
- Native verifier: 246 components, 246 assigned/native-mapped footprints,
  709 pin memberships, 201 nets; default ERC 0/0; expanded ERC 0/3
  footprint-filter warnings.
- 49-key layout, board outline and camera cutout unchanged from the verified
  production baseline.
- Single-sided SMT confirmed: 246 footprints on F.Cu, 0 on B.Cu.
- Three optical fiducials: 1 mm F.Cu dots with 2 mm F.Mask openings at
  (60,30), (60,183) and (138,184) mm.
- Gerber, drill, IPC-D-356, CPL, BOM, PDF and STEP exports all completed.
- Full release audit: `hardware/validation/release-audit-20261111/audit.md`.
  Fiducials and the assembly mapping pass. Four consignment lines remain
  (SW1–SW52, D50, U1, J2), plus the DSI clock/data-0 mismatch and the two
  power-stage loop waivers.
- `RELEASE-WAIVERS.md` records the performance/sourcing items that need owner
  sign-off. They do not block bare-board fabrication; they do block a claim of
  full product qualification, and the consignment parts must be received before
  assembly can start.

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
   assembly viewer; the stock snapshot is dated 2026-11-12.
5. JP1 is an unpopulated copper jumper. Charging stays disabled.
6. B.Paste and B.Silkscreen are intentionally empty.

## Open qualifications — not closed by this package

- **Mechanical:** SW53 moved 2.63 mm left to clear the front-side deployed Hall
  sensor. Re-check the enclosure/service opening, camera-cap seating, magnet
  retention and FFC bend in the full assembly.
- **Magnetic:** the TMAG5231 sensors are omnipolar and sense the field
  perpendicular to the package top. The magnet track is at X ≈ 99.75 mm with
  deployed/retracted centres Y = 26.05 / 34.05 mm. Trip/release margin,
  sensor height and stray-field immunity still need first-article measurement.
- **Power:** the verified production power placement is retained. The U4/L1
  buck-boost loop and U9/L2 backlight loop are longer than TI's layout
  guidance; measure efficiency, ripple, thermal rise and load steps on first
  articles. The compact power draft in
  `hardware/rev1/proposals/compact-power-layout/` was not adopted because its
  U4 EN pad is unreachable.
- **High speed:** measured board lengths are CSI clock 0.000 mm, CSI data 0
  0.235 mm, CSI data 1 0.000 mm, DSI data 1 0.000 mm. The DSI clock still
  differs by 2.739 mm and DSI data 0 by 1.851 mm; both use short B.Cu
  crossings. The USB FS pair differs by 6.443 mm and is not a controlled
  differential pair. The 2.4 GHz RF trace is 0.2 mm (~41 Ω on this stack).
  These are first-article display/USB/RF performance risks, not bare-board
  fabrication defects. Verify eye, skew and radiated emissions on the first
  articles; do not treat the board as signal-integrity-qualified.
- **Assembly:** the turnkey BOM/CPL is prepared. 177 of 232 references are
  mapped to LCSC part numbers; 55 references are four consignment lines
  (SW1–SW52, D50, U1, J2). LCSC stock was checked on 2026-11-12; JLCPCB catalog
  availability is confirmed when the BOM is uploaded. Ship the exact parts or
  approve the documented alternates, then recheck every line in the JLC assembly
  viewer before payment. See `JLCPCB_READINESS.md`.
- **Product:** firmware, display, camera, motor, battery and charger
  qualification remain open. Do not power the board.
