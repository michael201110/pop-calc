# Release audit — pop!calc Rev1 compact-power board

Board SHA-256: `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

Board: 85.05 × 163.75 mm, 4 layers, 1.0192 mm, ENIG, rev 1.0

## Findings

| Severity | Area | Finding | Action |
|---|---|---|---|
| PASS | Assembly | Double-sided SMT: 231 F.Cu + 1 B.Cu (J2 battery connector) | JLCPCB must quote and assemble both sides |
| PASS | Assembly | 3 optical fiducials | None |
| PASS | Assembly | 3D models on all 232 physical footprints | None |
| PASS | Assembly | 177/232 refs mapped to LCSC; 55 refs on four consignment lines | Ship exact SW1–SW52, D50, U1, J2 or approve documented alternates |
| WARN | Mechanical | Battery connector J2 moved to B.Cu at (63.5, 87.0), 2.5 mm right and 4 mm down; pinout is mirrored by the side change | Verify battery pack wiring, connector access, strain relief and enclosure clearance |
| PASS | Assembly | Exam-mode LED D50 remains on F.Cu (top side) at (121.243, 120.559) | Confirm the light-pipe/visibility in the enclosure |
| PASS | Power | U4–L1 4.50 mm; REG_L1/REG_L2 4.01/4.01 mm; FB 3.40 mm | Layout now compact; measure efficiency/ripple/thermal on first article |
| PASS | Power | U9–L2 4.92 mm; BL_SW 7.58 mm | Layout now compact; measure boost efficiency/EMI/thermal on first article |
| PASS | High speed | DSI clock skew 0.132 mm; DSI data-0 skew 0.156 mm | Within 0.254 mm guideline; verify eye/skew on first article |
| WARN | High speed | DSI clock and data-0 still use short B.Cu crossings | Verify reference-plane continuity and eye on first article |
| PASS | High speed | CSI pairs ≤0.235 mm | Within guideline |
| WARN | High speed | USB FS U1-to-ESD pair 0.155 mm; total net difference 6.826 mm including Type-C fan-out | FS is tolerant; verify enumeration and eye |
| PASS | High speed | High-speed ground reference: 19 net/side records; 0.000 mm unsupported | Keep the In1/In2 reference and return-via stitching in future revisions |
| PASS | RF | RF trace width 0.150 mm (~50 Ω on this stack) | Verify VSWR/range on first article |
| PASS | Mechanical | Camera guide holes at (99.8,41.25), (137.8,30.60), (137.8,40.25), r=1.1 mm; topmost 7.50 mm from top edge | None |
| WARN | Mechanical | SW53 at 92.30,30.84; moved 2.63 mm left | Re-check enclosure/service opening and component heights |
| WARN | Mechanical | Enclosure and PCB references remain concept/no-height-approval | Physical height/service-opening check required |

## Metrics

- Footprints: 246 (232 SMD, 0 THT, 14 unspecified)
- Sides: 245 front / 1 back; SMD 231 front + 1 back (J2)
- Fiducials: 3; test points: 13
- Track widths: {0.1191: 207, 0.15: 289, 0.1537: 64, 0.2: 652, 0.2002: 3525, 0.2028: 11, 0.2102: 306, 0.22: 5, 0.24: 2, 0.25: 17, 0.3: 3, 0.34: 6, 0.35: 4, 0.36: 2, 0.5: 2, 0.52: 5, 0.55: 143}
- Vias: 565 × 0.50/0.30 mm, annular 0.100 mm
- DRC: [0, 0, 0]; ERC: 0
- CPL rows: 232 (231 top + 1 bottom); JLC BOM lines/refs: 59/232; mapped/consign refs: 177/55
- 3D models: 232/232 physical footprints ({'Exact library model': 164, 'Generated envelope': 56, 'Generic envelope': 11, 'Vendor STEP': 1})
- Pair mismatches (mm): {'/CSI_CLKP': 0.0, '/CSI_DATAP0': 0.235, '/CSI_DATAP1': 0.0, '/DSI_CLKP': 0.132, '/DSI_DATAP0': 0.156, '/DSI_DATAP1': 0.0, '/USB_FS_DP': 6.826}
- USB FS U1-to-ESD pair: 0.155 mm; total net difference 6.826 mm including Type-C fan-out
- High-speed ground reference: 19 net/side records; 0.000 mm unsupported
- RF widths (mm): [0.15]
- Power: {'U4_L1_centre_mm': 4.5, 'REG_L1_len_mm': 4.009, 'REG_L2_len_mm': 4.009, 'REG_FB_len_mm': 3.405, 'U9_L2_centre_mm': 4.918, 'U9_D51_centre_mm': 3.757, 'BL_SW_len_mm': 7.581, 'U4_EN_pad_net': '/Power/REG_EN'}
- SW53: [92.3, 30.839]; Halls: {'U13': [99.6, 26.05], 'U12': [99.6, 34.05]}
