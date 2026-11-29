# PCB verification — 12 November 2026 (pre-J2-flip checkpoint)

Board: `hardware/popcalc.kicad_pcb`

> **Historical checkpoint.** The measurements below describe the board before
> the battery connector J2 was moved to B.Cu. The current board SHA-256 is
> `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`; it
> passes 0 DRC / 0 unconnected / 0 parity and 0 ERC with J2 on B.Cu and 231/1
> front/back SMD. Current DRC evidence:
> `hardware/validation/pcb-work-check-20261112/drc-j2flip.rpt` and
> `hardware/validation/release-audit-20261112-battflip/audit.md`.

| State | SHA-256 |
|---|---|
| Before 3D-model pass | `f02e0d1cfd6d39968eb21f7bb2c3067e9573270cf7866458dd55bf317fe86ebe` |
| After 3D-model pass | `7453bc5339f1c4e0e4d153686d2a51aa294cc7c745651ff7753e289e83d2cd7b` |

The 3D-model pass was structurally non-destructive: both board states have the
same 246 footprint references, 5,816 tracks/vias, 202 nets and 4 zones. The
footprint positions, orientations, pad nets, track widths and track lengths are
identical; only 3D-model entries changed.

## Electrical / DRC result

| Check | Result |
|---|---|
| DRC | **0 violations, 0 unconnected, 0 schematic-parity issues** |
| Schematic ERC | **0 violations** |
| Footprints | 246 total; 232 SMD; 0 on B.Cu |
| Key layout | 49 key switches |
| Outline | 85.05 × 163.75 mm |
| Stackup / thickness | 4 layers; 1.0192 mm encoded |
| Vias | 567, all 0.5 mm diameter / 0.30 mm drill |
| Nets | 202 |
| Fiducials | 3: F.Cu r=0.5 mm, F.Mask r=1.0 mm at (60,30), (60,183), (138,184) |
| Camera guide holes | r=1.1 mm at (99.8,41.25), (137.8,30.60), (137.8,40.25) |
| Topmost camera hole | Y=30.60 mm; 7.50 mm below the Y=23.10 mm top edge |

The only tracks under 0.2 mm are the intended impedance/control nets:

- 0.1191 mm: CSI and DSI clock/data pairs.
- 0.15 mm: REG_EN, REG_PFM, CHG_ILIM, USB_EN1/2, LCD_BL_PWM, MOTOR_IN1/2,
  MON_GATE, RF_ANT_50R.
- 0.1537 mm: USB FS pair.

All of those widths are covered by the project `.kicad_dru` rules.

## New work found: compact power and backlight stages

The new board moves the U4/L1 buck-boost and U9/L2 backlight stages into the
compact positions. The previous audit power-loop failures are closed:

| Metric | Release board | Current board | Improvement |
|---|---:|---:|---:|
| U4–L1 centre distance | 28.09 mm | **4.50 mm** | 6.2× shorter |
| REG_L1 net length | 30.31 mm | **4.009 mm** | 7.6× shorter |
| REG_L2 net length | 41.14 mm | **4.009 mm** | 10.3× shorter |
| REG_FB net length | 74.78 mm | **3.405 mm** | 22× shorter |
| U9–L2 centre distance | 80.0 mm | **4.918 mm** | 16× shorter |
| U9–D51 centre distance | 37.2 mm | **3.757 mm** | 9.9× shorter |
| BL_SW net length | 86.18 mm | **7.581 mm** | 11.4× shorter |

U4 pad 14 is connected to `/Power/REG_EN`, so the previous compact-stage
enable-pad blockage is resolved. This is a real improvement over the release
candidate, not just a model change.

Fifteen components moved relative to the release CPL, all in the power/backlight
area: U4, L1, L2, U9, D51, C9, C11, C12, C13, C58, C59, R30, R31, R94 and R95.
The BOM reference set is unchanged.

High-speed routing also improved: DSI clock/data-0 skew is 0.132/0.156 mm, the
USB FS U1-to-ESD pair is 0.155 mm matched (6.826 mm total-net difference
including Type-C fan-out), the RF trace is 0.15 mm, and the ground-reference
audit reports 0.000 mm unsupported on 19 net/side records.

## Release package

The current fabrication package is
`hardware/fabrication/rev1-20261112-battflip/`, generated from the battery-flip
board with SHA `83d9ef3a…77bee1`. It contains regenerated Gerbers, drill,
IPC-D-356, both-side CPL, BOM, front/back assembly PDFs, board STEP,
board-plus-models STEP, DFM, DRC and ERC. The BOM reference set is unchanged;
the CPL has 232 rows (231 top + 1 bottom, J2).

The earlier single-sided `hardware/fabrication/rev1-20261112/` package (board
SHA `7453bc53…d2cd7b`) describes the pre-flip board and remains as history. The
old `hardware/fabrication/rev1-20261111/` package also remains as history. Do
**not** fabricate or assemble from either older package.

## 3D-model status

All 232 physical footprints now have exactly one 3D model:

| Kind | Count |
|---|---:|
| Exact KiCad library model | 164 |
| Generic library envelope | 11 |
| Generated envelope | 56 |
| Vendor STEP (Waveshare module) | 1 |

The 13 test points and JP1 are copper-only features and intentionally have no
body model. See `3d-model-coverage.csv` for every reference and model path.

### Renders and STEP

- `top-3d.png` — full top view.
- `iso-3d.png` — full isometric view.
- `left-connectors-3d.png` — J2/J3/J4 and key-switch close-up.
- `module-area-3d-v2.png` — U1, J60, J61, J63 and power-stage close-up.
- `popcalc-board-with-models.step` — 9.26 MB board-plus-components STEP.

### Ultra Librarian note

Ultra Librarian has a page for the Amphenol SFW15R-1STE1LF, but it explicitly
reports **No 3D Model Available**. The Molex 52271 and TI TPS63070 pages exist
but require a free Ultra Librarian login to download. No account was created.
The current board uses public vendor/KiCad models and generated envelopes; if
you want exact Ultra Librarian STEPs for those parts, sign in and provide the
downloads and they can be swapped in without touching copper.
