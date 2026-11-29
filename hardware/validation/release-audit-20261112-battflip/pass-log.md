# Compact-power pass log — 12 November 2026

Board: `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`

## Compact power and backlight

The U4/L1 buck-boost and U9/L2 backlight stages were moved into the compact
positions. The previous audit power failures are closed at layout level:

- U4–L1 centre: **4.500 mm** (was 28.09)
- REG_L1 / REG_L2: **4.009 / 4.009 mm** (was 30.31 / 41.14)
- REG_FB: **3.405 mm** (was 74.78)
- U9–L2 centre: **4.918 mm** (was 80.0)
- U9–D51 centre: **3.757 mm** (was 37.2)
- BL_SW: **7.581 mm** (was 86.18)
- U4 pad 14 net: `/Power/REG_EN`

Fifteen components moved relative to the rev1-20261111 CPL: U4, L1, L2, U9,
D51, C9, C11, C12, C13, C58, C59, R30, R31, R94 and R95. The BOM reference set
is unchanged.

## Battery connector J2

J2 was moved from F.Cu to B.Cu and shifted from (61.0, 83.0) to
(63.5, 87.0) mm, rotation 0. The three battery nets were locally rerouted:
PACK_CONN_P to the existing B.Cu node at (65.259, 84.58), PACK_NTC to the
existing B.Cu branch at (63.217, 82.922), and GND to the existing GND via at
(62.904, 83.968). The old F.Cu battery stubs and the obsolete B.Cu horizontal
were removed. DRC is clean and all three pads are connected.

The side change mirrors the connector pin order. Verify the battery pack
wiring and connector access before plugging in a pack.

## Exam-mode LED

D50 remains on F.Cu (top side) at (121.243, 120.559) mm. It was not moved to the
top edge; the confirmed requirement is that it stays on the top side.

## Verification

- DRC: 0 violations / 0 unconnected / 0 parity.
- SMT: 231 F.Cu + 1 B.Cu (J2); double-sided assembly.
- ERC: 0 violations.
- DSI clock/data-0 skew: 0.132/0.156 mm.
- USB FS U1-to-ESD pair: 0.155 mm; total net difference 6.826 mm including Type-C fan-out.
- High-speed ground reference: 19 net/side records; 0.000 mm unsupported.
- RF width: 0.1500 mm.
- Camera holes and three fiducials retained.
- 232/232 physical footprints have a 3D model.

## 3D models

The model pass added vendor, KiCad-library and generated envelopes without
changing copper. Coverage is 164 exact library models, 11 generic library
envelopes, 56 generated envelopes and 1 vendor STEP. See
`hardware/validation/pcb-work-check-20261112/3d-model-coverage.md`.

## Supersession

This package supersedes both rev1-20261111 and the single-sided rev1-20261112
package. Those packages remain as history but do not match the current copper
or placement.
