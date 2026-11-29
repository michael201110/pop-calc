# Release audit — pop!calc Rev1

Board SHA-256: `0ffdc09763348108d9c1152441431a0548f363ce2629e9b9fbb9db13757d0dde`

Board: 85.05 × 163.75 mm, 4 layers, 1.0192 mm, ENIG, rev 1.0

## Findings

| Severity | Area | Finding | Action |
|---|---|---|---|
| PASS | Assembly | 0 footprints on B.Cu; single-sided SMT | None |
| PASS | Assembly | 3 fiducials | None |
| WARN | Assembly | 177/232 refs mapped to LCSC; 55 refs on four consignment lines | Ship exact SW1–SW52, D50, U1, J2 or approve documented alternates |
| WARN | Fab | Min track 0.1191 mm is impedance-controlled; confirm with fabricator | Order impedance coupon |
| FAIL | High speed | /DSI_CLKP mismatch 2.739 mm | Length-match or document waiver |
| FAIL | High speed | /DSI_DATAP0 mismatch 1.851 mm | Length-match or document waiver |
| WARN | High speed | USB FS mismatch 6.443 mm; FS tolerance is loose | First-article USB test |
| WARN | High speed | RF trace widths [0.2002] mm; 0.2 mm is ~40 ohm on this stack | Verify RF match or adjust width |
| FAIL | High speed | /DSI_CLKP//DSI_CLKN use different layers | Route on one reference layer |
| FAIL | Power | U4-L1 centres 28.09 mm | Compact the buck-boost stage |
| FAIL | Power | Switch nets REG_L1/REG_L2 30.31/41.14 mm | Shorten switching loops |
| WARN | Power | Feedback net 74.78 mm | Keep feedback short/away from switch node |
| FAIL | Power | U9-L2 centres 80.0 mm | Compact the backlight stage |
| FAIL | Power | BL_SW net 86.18 mm | Shorten the boost switch loop |
| PASS | Mechanical | Hall centres on the Fusion magnet track | None |
| WARN | Mechanical | SW53 at 92.30,30.84; moved 2.63 mm left | Re-check enclosure/service opening |

## Metrics

- Footprints: 246 (232 SMD, 0 THT, 14 unspecified)
- Sides: 246 front / 0 back
- Fiducials: 3; test points: 13
- Track widths: {0.1191: 143, 0.2: 116, 0.2002: 4033, 0.2028: 11, 0.2102: 347}
- Vias: 478 × 0.5/0.3 mm, annular 0.1 mm
- DRC: [0, 0, 0]; ERC default: {'error': 0, 'warning': 0, 'exclusions': 0}
- CPL rows: 232; JLC BOM lines/refs: 59/232; mapped/consign refs: 177/55
- Pair mismatches (mm): {'/CSI_CLKP': 0.0, '/CSI_DATAP0': 0.235, '/CSI_DATAP1': 0.0, '/DSI_CLKP': 2.739, '/DSI_DATAP0': 1.851, '/DSI_DATAP1': 0.0, '/USB_FS_DP': 6.443}
- RF widths (mm): [0.2002]
- Power: {'U4_L1_centre_mm': 28.09, 'REG_L1_len_mm': 30.31, 'REG_L2_len_mm': 41.14, 'REG_FB_len_mm': 74.78, 'U9_L2_centre_mm': 80.0, 'U9_D51_centre_mm': 37.2, 'BL_SW_len_mm': 86.18}
- SW53: [92.3, 30.839]; Halls: {'U13': [99.6, 26.05], 'U12': [99.6, 34.05]}
