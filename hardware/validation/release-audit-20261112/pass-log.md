# Compact-power pass log — 12 November 2026

Board: `7453bc5339f1c4e0e4d153686d2a51aa294cc7c745651ff7753e289e83d2cd7b`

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

## Verification

- DRC: 0 violations / 0 unconnected / 0 parity.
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

This package supersedes the rev1-20261111 fabrication package. The old package
remains as history but does not match the current copper or placement.
