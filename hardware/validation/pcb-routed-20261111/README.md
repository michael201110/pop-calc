# Routed PCB verification — 11 November 2026

> **Superseded.** This record covers the B.Cu Hall iteration. The final board
> is single-sided with F.Cu Halls; see
> `hardware/validation/pcb-single-sided-20261111/` and
> `hardware/fabrication/rev1-20261111/`.

KiCad 10.0.5 · board SHA-256
`21baa2a4493acdc8c27987cb6ab03c70922e95d0e4f71ec9a7bb955da4e0d837`

## Result

| Check | Result |
|---|---|
| `kicad-cli pcb drc --severity-all` | 0 violations, 0 unconnected items, 0 schematic-parity findings |
| Native verifier | 246 components, 246 assigned/native-mapped footprints, 709 pin memberships, 201 nets |
| Default ERC | 0 errors / 0 warnings |
| Expanded ERC | 0 errors / 3 footprint-filter warnings |
| Charging | disabled (`JP1` open) |
| `manufacturing_ready` | false |

The DRC ignores the project-configured non-electrical checks recorded in
`drc.json`: missing courtyard, track endpoint not centred on via, tuning
profile geometry, footprint-filter mismatch and footprint-type mismatch.

## What changed from the last 0-DRC production board

Only four footprints moved, all to the Fusion-derived camera magnet track:

| Ref | From | To | Side |
|---|---|---|---|
| U13 | (96.07, 132.153) 90° | (99.6, 26.05) 90° | B.Cu |
| U12 | (58.241, 173.896) 180° | (99.6, 34.05) 90° | B.Cu |
| C66 | (77.973, 32.97) 90° | (99.0, 29.05) 180° | B.Cu |
| C65 | (80.511, 36.802) 90° | (99.0, 37.05) 180° | B.Cu |

- U13 is the deployed sensor, U12 the retracted sensor. The magnet track is at
  X ≈ 99.75 mm; the deployed/retracted magnet centres are Y = 26.05 / 34.05 mm.
- A B.Cu +3V3 bus joins U13.1, C66.1, U12.1 and C65.1, with a 0.5/0.3 mm via
  at (100.775, 31.0) mm to the In2 +3V3 plane.
- D52 → U12 and D53 → U13 are routed as 0.2 mm camera-sense lines.
- The board outline, the 49-key layout and all locked connectors are unchanged.
  A footprint-by-footprint comparison against the pre-change board found only
  the four intended moves.

## Open release gates

- The four Hall parts are the only B.Cu SMT components. This is not the
  single-sided assembly specified for the project; the owner must accept a
  second assembly side, move SW53 to free the front-side deployed-sensor
  position, or re-qualify the sensor on F.Cu.
- Magnet field/trip/release margin, sensor height, camera-cap seating,
  enclosure interference and the moving-flex bend are not verified.
- Power integrity, thermal performance, DFM and Gerber/pick-place release are
  not complete. Do not fabricate or power the board.
- The compact power draft was not adopted; its U4 EN pad is unreachable. See
  `hardware/rev1/proposals/compact-power-layout/README.md`.

## Reproduce

```powershell
kicad-cli pcb drc --severity-all --format json --output drc-local.json hardware/popcalc.kicad_pcb
python hardware/tools/verify_schematic_layout_inputs.py --output <fresh-empty-directory>
```
