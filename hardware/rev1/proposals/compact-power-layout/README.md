# Compact power / camera-Hall draft — evaluation record

11 November 2026 · KiCad 10.0.5

## What this draft is

This is the compact power-layout branch developed from the 9 November routing
candidate. It moves the two switching stages closer together and relocates the
two camera-limit Hall sensors to the moving-cap magnet track:

| Reference | Function | Compact position / side |
|---|---|---:|
| U4 | TPS63070 buck-boost | 126.0, 97.5 mm · F.Cu |
| L1 | 1.5 µH buck-boost inductor | 126.0, 93.0 mm · F.Cu |
| U9 | TPS61169 backlight boost | 121.0, 79.0 mm · F.Cu |
| L2 | 10 µH backlight inductor | 119.4, 83.65 mm · F.Cu |
| U13 | TMAG5231 deployed sensor | 99.6, 26.05 mm · B.Cu |
| U12 | TMAG5231 retracted sensor | 99.6, 34.05 mm · B.Cu |
| C66 | deployed-sensor bypass | 99.0, 29.05 mm · B.Cu |
| C65 | retracted-sensor bypass | 99.0, 37.05 mm · B.Cu |

The Hall positions come from the saved Fusion v12 camera assembly, using the
mounting-bore registration transform KiCad X = 119.40 + Fusion X and
KiCad Y = 19.45 − Fusion Y. The magnet track is approximately X = 99.75 mm;
the deployed/retracted magnet centres map to Y = 26.05 / 34.05 mm.

## Why it was not adopted

The compact placement makes U4 pin 14 (`/Power/REG_EN`) unreachable:

- On F.Cu, the SYS_RAW feed to pins 12/13 runs immediately above pin 14, and
  the C9 input capacitor is immediately left of it. The 0.5 mm pad pitch leaves
  no 0.2 mm-clearance corridor between pins 13, 14 and 15.
- On B.Cu, the 0.55 mm `/Power/REG_3V3` distribution trace runs directly under
  pin 14. A through-via on pin 14 would short to REG_3V3; moving that trace is
  blocked by pin 15/GND and the KEY_COL6 trace below it.
- Moving U4 down/left breaks the compact power routing; moving it up collides
  with L1. Rotating it requires a complete power-stage re-layout.

The compact placement also occupies the corridor used by the production USB
DP/DM routes. The draft's USB nets were reduced to connector fragments, and
the remaining gap runs through the new power/keyboard routing. The production
baseline keeps those verified routes intact.

## Outcome used on the production board

The production board retains its verified power placement and routing. Only
the camera Hall positions were carried over. The final single-sided iteration
places U12/U13 and C65/C66 on F.Cu:

- U13 stays at (99.6, 26.05) mm and U12 at (99.6, 34.05) mm, both at 270°.
  The TMAG5231 is omnipolar and senses perpendicular to the package top, so
  the in-plane rotation preserves the Z-axis response.
- SW53 moved 2.63 mm left to clear the front-side deployed sensor. The
  enclosure/service opening must be re-checked at the new position.
- A front-side +3V3 bus feeds the four pads and connects to the In2 plane
  through a via at (100.9, 31.5) mm. The C65 branch crosses under P4_BOOT_N on
  B.Cu.
- D52 → U12 and D53 → U13 are routed as 0.2 mm camera-sense lines.
- The board verifies at 0 DRC findings, 0 unconnected items, 0 parity and
  0 B.Cu SMT components.

The magnet field, trip/release margin, sensor height and switch/enclosure fit
are not qualified by this layout. The compact power placement was **not**
adopted.

## Files

- `popcalc-compact-power-hall.kicad_pcb` — the compact draft after the Hall
  move and zone refill (SHA-256 `c8e5f350…6d8ad3`).
- `popcalc-compact-power-hall.kicad_dru` — the draft rules, including the
  0.15 mm low-current exception.
- `drc-compact-power-hall.json` — the draft's DRC report: 6 findings,
  11 unconnected items, 0 parity findings.

The working scripts and intermediate routing passes are in the 11 November
Codex work directory, not in this curated copy. Do not fabricate or power this
draft.
