# DFM report — pop!calc Rev1 main PCB

Board SHA-256: `0ffdc09763348108d9c1152441431a0548f363ce2629e9b9fbb9db13757d0dde`

| Check | Result | Status |
|---|---|---|
| Board outline | 85.05 × 163.75 mm | PASS |
| Layer count / thickness | 4 layers / 1.0192 mm | PASS |
| Copper finish | ENIG | PASS |
| Footprints | 246 total / 246 front / 0 back | PASS |
| SMT assembly side | 232 SMD, 0 on B.Cu | PASS — single-sided |
| Assembly fiducials | 3 F.Cu fiducial dots | PASS |
| Track widths | min 0.1191 mm; distribution {0.1191: 143, 0.2: 116, 0.2002: 4033, 0.2028: 11, 0.2102: 347} | CONDITIONAL — impedance feature, confirm with fab |
| Vias | 478 through vias; min 0.5/0.3 mm; ring 0.1 mm | PASS |
| Zone fills | 2 zones, 0 unfilled | PASS |
| DRC | 0 violations, 0 unconnected, 0 parity | PASS |
| Assembly CPL | 232 rows (front SMD) | PASS |
| BOM | 59 JLC lines / 232 refs; 4 consignment lines | PASS — sourcing mapped |
| Gerbers | 12 files including job file | PASS |
| Drill | 5 files (PTH/NPTH/maps) | PASS |

## Conditions

- The 0.1191 mm impedance-controlled traces are above JLCPCB's 0.09 mm multilayer minimum but below the 5 mil outer-layer default. Submit the impedance stack and coupon request with the order; do not accept a substitution without rechecking the 100 Ω geometry.
- The BOM is mapped to LCSC part numbers: 177 of 232 references are in the JLCPCB BOM, and four lines (55 references) are consigned. Bare-board fabrication can proceed; turnkey assembly can start after the consignment parts are received or the documented alternates are approved.
- The CPL uses KiCad's Y-up Gerber convention. Upload it with the Gerbers and confirm alignment in the fabricator's viewer.
- The board is single-sided SMT; B.Paste and B.Silkscreen are intentionally empty.
- DRC ignores the project-configured checks listed in `dfm-report.json`. They are non-electrical checks already reviewed in the project.
