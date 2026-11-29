# Single-sided routed PCB verification — 11 November 2026

> **Superseded.** The current battery-flip board is verified in
> `hardware/validation/release-audit-20261112-battflip/` and released in
> `hardware/fabrication/rev1-20261112-battflip/`.

KiCad 10.0.5 · board SHA-256
`0ffdc09763348108d9c1152441431a0548f363ce2629e9b9fbb9db13757d0dde`

## Result

| Check | Result |
|---|---|
| `kicad-cli pcb drc --severity-all` | 0 violations, 0 unconnected items, 0 schematic-parity findings |
| Native verifier | 246 components, 246 assigned/native-mapped footprints, 709 pin memberships, 201 nets |
| Default ERC | 0 errors / 0 warnings |
| Expanded ERC | 0 errors / 3 footprint-filter warnings |
| SMT side | 232 SMD footprints, all on F.Cu; **0 footprints on B.Cu** |
| Charging | disabled (`JP1` open) |
| `manufacturing_ready` | false — sourcing, mechanical and performance qualifications remain |

## What changed from the B.Cu Hall board

- U12/U13 moved to F.Cu at 270° at the same camera-magnet centres:
  U13 deployed (99.6, 26.05) mm; U12 retracted (99.6, 34.05) mm.
  The TMAG5231 is omnipolar and senses the field perpendicular to the package
  top, so the in-plane rotation does not change the sensing axis.
- C65/C66 moved to F.Cu at (96.8, 37.05) and (98.8, 30.5) mm.
- SW53 moved 2.63 mm left, from X 94.93 to 92.30 mm, to clear the front-side
  deployed Hall sensor. The REG_EN branch was re-routed to the existing
  25.701 mm trunk.
- The +3V3 Hall bus is on F.Cu with one via to In2 at (100.9, 31.5) mm; the
  C65 branch crosses under P4_BOOT_N on B.Cu via (96.5, 37.8) mm.
- D52 → U12 and D53 → U13 were re-routed to the front-side pads.
- Three optical fiducials were added as 1 mm F.Cu dots with 2 mm F.Mask
  openings at (60,30), (60,183) and (138,184) mm.
- All other 241 footprints, the 49-key layout, the board outline and the camera
  cutout are unchanged.

The full release audit is in `hardware/validation/release-audit-20261111/`.

A footprint-by-footprint comparison against the B.Cu Hall board found exactly
five changed placements: C65, C66, SW53, U12 and U13.

## Manufacturing package

`hardware/fabrication/rev1-20261111/` contains Gerbers, separate PTH/NPTH drill
files, IPC-D-356, front CPL, KiCad BOM, front assembly PDF, board STEP, board
statistics and the DFM report. See its `RELEASE.md` for order conditions and
the open qualifications.

## Open qualifications

- SW53's enclosure/service opening must be re-checked at the new X position.
- Magnet trip/release margin, sensor height, camera-cap seating, FFC bend and
  enclosure interference remain unmeasured.
- U4/L1 and U9/L2 power loops remain longer than TI guidance; first-article
  efficiency/ripple/thermal/load-step testing is required.
- DSI clock differs by 2.739 mm and DSI data 0 by 1.851 mm, both with short
  B.Cu crossings. CSI pairs are within 0.235 mm. USB FS differs by 6.443 mm;
  the 2.4 GHz RF trace is 0.2 mm (~41 Ω). Verify display/USB/RF on first
  articles.
- Turnkey assembly is not order-ready: no approved LCSC/assembly BOM.
- Do not power the board.
