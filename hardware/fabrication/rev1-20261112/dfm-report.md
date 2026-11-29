# DFM report — pop!calc Rev1 compact-power board

12 November 2026 · KiCad 10.0.5 · board SHA-256
`7453bc5339f1c4e0e4d153686d2a51aa294cc7c745651ff7753e289e83d2cd7b`

## Checks

| Check | Result | Status |
|---|---|---|
| Outline | 85.05 × 163.75 mm; closed, 3 holes | PASS |
| Layers | 4 copper layers | PASS |
| Thickness | 1.0192 mm encoded | PASS |
| Min track | 0.1191 mm (impedance/control rules) | PASS |
| Min clearance | 0.2000 mm; U4 local 0.15 mm rule | PASS |
| Vias | 567 × 0.50/0.30 mm | PASS |
| Min drill | 0.30 mm | PASS |
| SMT side | 232 front SMD; 0 back footprints | PASS |
| Fiducials | 3 optical fiducials | PASS |
| Zones | 4 zones, 0 unfilled | PASS |
| DRC | 0 violations, 0 unconnected, 0 parity | PASS |
| Assembly CPL | 232 front SMD rows | PASS |
| BOM | 59 JLC lines / 232 refs; 55 consign refs | PASS |
| 3D models | 232/232 physical footprints modeled | PASS |
| Gerbers | 12 files including job file | PASS |
| Drill | 5 files (PTH/NPTH/maps/report) | PASS |

## Conditions

- The 0.1191 mm impedance traces are above JLCPCB's 0.09 mm multilayer minimum but below the 5 mil outer-layer default. Submit the impedance stack and coupon request with the order; do not accept a substitution without rechecking the 100 Ω geometry.
- The assembly BOM is mapped: 177 of 232 references have LCSC part numbers; four lines (55 references) are consigned. Recheck every line in the JLC assembly viewer before payment.
- The CPL uses KiCad's Y-up Gerber convention. Upload it with the Gerbers and confirm alignment in the fabricator's viewer.
- The board is single-sided SMT; B.Paste and B.Silkscreen are intentionally empty.
- DRC ignores the project-configured checks listed in `dfm-report.json`. They are non-electrical checks already reviewed in the project.

## Design notes

- Compact power stage: U4–L1 4.50 mm; REG_L1/REG_L2 4.01/4.01 mm; REG_FB 3.40 mm.
- Compact backlight stage: U9–L2 4.92 mm; BL_SW 7.58 mm.
- DSI clock/data-0 skew: 0.132/0.156 mm.
- USB FS U1-to-ESD pair: 0.155 mm; total net difference 6.826 mm including Type-C fan-out (FS tolerant; verify enumeration).
- High-speed ground reference: 19 net/side records; 0.000 mm unsupported away from vias or the USB connector.
- RF trace width: 0.1500 mm.
