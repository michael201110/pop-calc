# DFM report — pop!calc Rev1 compact-power battery-flip board

12 November 2026 · KiCad 10.0.5 · board SHA-256
`83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

## Checks

| Check | Result | Status |
|---|---|---|
| Outline | 85.05 × 163.75 mm; closed, 3 holes | PASS |
| Layers | 4 copper layers | PASS |
| Thickness | 1.0192 mm encoded | PASS |
| Min track | 0.1191 mm (impedance/control rules) | PASS |
| Min clearance | 0.2000 mm; U4 local 0.15 mm rule | PASS |
| Vias | 565 × 0.50/0.30 mm | PASS |
| Min drill | 0.30 mm | PASS |
| SMT side | 231 front SMD + 1 back SMD (J2); double-sided | PASS — two sides |
| Fiducials | 3 optical fiducials | PASS |
| Zones | 4 zones, 0 unfilled | PASS |
| DRC | 0 violations, 0 unconnected, 0 parity | PASS |
| Assembly CPL | 232 rows: 231 top + 1 bottom | PASS |
| BOM | 59 JLC lines / 232 refs; 55 consign refs | PASS |
| 3D models | 232/232 physical footprints modeled | PASS |
| Gerbers | 12 files including job file | PASS |
| Drill | 5 files (PTH/NPTH/maps/report) | PASS |

## Conditions

- The 0.1191 mm impedance traces are above JLCPCB's 0.09 mm multilayer minimum but below the 5 mil outer-layer default. Submit the impedance stack and coupon request with the order; do not accept a substitution without rechecking the 100 Ω geometry.
- The assembly BOM is mapped: 177 of 232 references have LCSC part numbers; four lines (55 references) are consigned. Recheck every line in the JLC assembly viewer before payment.
- The CPL uses KiCad's Y-up Gerber convention. Upload it with the Gerbers and confirm alignment in the fabricator's viewer.
- The board is double-sided SMT: 231 front SMD and J2 on the back. B.Paste/B.Silkscreen contain J2 only. JLCPCB must quote and assemble both sides; confirm the back-side rotation and battery pinout.
- DRC ignores the project-configured checks listed in `dfm-report.json`. They are non-electrical checks already reviewed in the project.

## Design notes

- Compact power stage: U4–L1 4.50 mm; REG_L1/REG_L2 4.01/4.01 mm; REG_FB 3.40 mm.
- Compact backlight stage: U9–L2 4.92 mm; BL_SW 7.58 mm.
- DSI clock/data-0 skew: 0.132/0.156 mm.
- USB FS U1-to-ESD pair: 0.155 mm; total net difference 6.826 mm including Type-C fan-out (FS tolerant; verify enumeration).
- High-speed ground reference: 19 net/side records; 0.000 mm unsupported away from vias or the USB connector.
- RF trace width: 0.1500 mm.
- Battery connector J2: B.Cu at (63.5, 87.0) mm, rotation 0; moved 2.5 mm right and 4 mm down from the front-side location. The connector pinout is mirrored by the side change; verify the battery pack wiring before plugging in.
- Exam-mode LED D50: remains on F.Cu (top side) at (121.243, 120.559) mm.
