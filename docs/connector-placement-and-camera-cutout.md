# Connector placement and pop-up-camera cutout — 9 November 2026

**Production update, 14 November 2026.** The centered Newhaven layout uses J61 at KiCad (89.80, 74.50) mm and J62 at (109.25, 68.45) mm. See the [production connector placements and checks](../hardware/validation/display-centered-20261114-production/README.md). Earlier display connector coordinates below are historical.

**Centered-screen study, 13 November 2026.** The proposed glass center is KiCad X 97.80 mm and Fusion X 47.50 mm. The nominal glass bottom is at KiCad Y 74.35 mm with a 1 mm gap to the first key row in the historical key layout. A future enclosure needs to clear the display stack above U1. See the [centered-screen study](../hardware/validation/display-centered-20261113/README.md).

**12 November 2026 update:** the active board is fully routed, **double-sided SMT** (battery connector J2 on B.Cu; exam-mode LED D50 on F.Cu) and reports **0 DRC findings, 0 unconnected items and 0 schematic-parity findings**. The camera limit Halls are at the Fusion-derived magnet track: U13 (deployed) at (99.6, 26.05) mm and U12 (retracted) at (99.6, 34.05) mm, both on **F.Cu** at 270° with C66/C65 bypasses. The TMAG5231 is omnipolar and senses the field perpendicular to the package top, so the in-plane rotation preserves the sensing axis. SW53 moved 2.63 mm left (from X 94.93 to 92.30 mm) to clear the front-side deployed sensor; its enclosure/service opening needs re-checking. Current board SHA-256: `83d9ef3a2d24d9e2ef69e20ef001db112407a5af07db9ad660efe9b6ab77bee1`. The compact power/backlight stage is now adopted; the camera, Hall and SW53 references below are unchanged. The battery connector J2 moved to B.Cu at (63.5, 87.0) mm, rotation 0; its harness pinout is mirrored by the side change and needs physical confirmation. The fabrication package is in `hardware/fabrication/rev1-20261112-battflip/`. See `schematic-closure-status.md` for the current board closure; the placement and cutout coordinates below remain the mechanical reference and are still not a tolerance-qualified release.

**Original 9 November status:** rough mechanical placement for the next layout pass. The board was still unrouted at that checkpoint. These positions are derived from the production BOM, the Newhaven Rev 4 drawing, and the saved Fusion v12 camera assembly. They are not a tolerance-qualified mechanical release.

## Placed connectors

Coordinates are KiCad PCB millimetres. All listed connectors are on F.Cu and locked.

| Ref | Part | Function | X | Y | Rot | Note |
|---|---|---|---:|---:|---:|---|
| J59 | U.FL-R-SMT-1(80) | RF coax | 60.0 | 26.5 | 0° | Top-left edge; DRC edge clearance now 0.25 mm |
| J60 | SFW15R-1STE1LF | Camera FFC, 15-pin | 123.3 | 50.0 | 0° | Centred under the camera cutout; opening faces the fixed-flex clamp |
| J61 | FH12-40S-0.5SH(55) | Display FFC, 40-pin | 96.7 | 72.5 | 0° | Nominal datum for the Newhaven 20.50 mm TFT mating tongue |
| J62 | 52271-0679 | Touch FFC, 6-pin | 63.5 | 72.5 | 0° | Both slots face +Y. Touch-tail mating and fold require a dry fit. |
| J63 | SM02B-SRSS-TB | Motor, 2-pin | 135.0 | 65.0 | 0° | Below the motor envelope, inside the right board edge |
| J2 | BM03B-ADHSS-GAN-ETB(HF) | Battery, 3-pin | 61.0 | 83.0 | 90° | Left edge above the battery; clear of the SW4 keepout |
| J3 | BM02B-ACHSS-GAN-ETF | 3.3 V bench input, 2-pin | 59.0 | 110.0 | 90° | Left edge between key rows |
| J4 | BM03B-ACHSS-GAN-ETF | UART, 3-pin | 59.0 | 120.0 | 90° | Left edge between key rows |

J1 remains at its existing locked USB-C position. The machine-readable copy is `hardware/rev1/manual-layout/connector-placement.csv`.

## Pop-up-camera cutout

### Fusion-to-PCB datum

The saved Fusion v12 assembly uses X 0–95, Y 0–180, Z 0–14 mm. Its PCB body is X 5–90, Y 14–177.5, Z 5.045–6.555 mm. The KiCad board is X 55.3–140.3, Y 23.33–186.83 mm. Therefore:

- Fusion X + 50.3 = KiCad X
- Fusion Y + 9.33 = KiCad Y
- The Fusion board top edge is Y = 14; the KiCad board top edge is Y = 23.33.

The camera module origin in Fusion is at (73, 14), which maps to KiCad (123.3, 23.33). The camera head is 8.5 × 8.5 × 4.52 mm; the flex is 35 × 16 mm; the bracket is 16 mm wide and its lower lip reaches 3.5 mm into the board.

### Current cutout geometry

The owner replaced the initial Fusion-derived notch with the stepped top-right cutout saved in the PCB. The current Edge.Cuts outline is:

| Feature | KiCad geometry |
|---|---|
| Main top edge | X 55.3–101.5 at Y 23.3 |
| Deep notch | X 101.5–109.5, Y 23.3–61.0 |
| Shallow notch | X 109.5–136.3, Y 23.1–46.8 |
| Right top tab | X 136.3–140.3 at Y 23.1 |
| Right edge / bottom | X 140.3, Y 23.1–186.8; bottom edge at Y 186.8 |

The three camera-module guide holes are circles on Edge.Cuts. On 12 November 2026 the pattern was shifted 0.1 mm upward so the topmost hole centre sits **7.5 mm below the right-tab top edge at Y = 23.1 mm**. The other two holes moved with it, preserving every hole-to-hole spacing:

| Hole | Center | Radius |
|---|---|---:|
| Left | (99.8, 41.25) | 1.1 |
| Right upper | (137.8, 30.6) | 1.1 |
| Right lower | (137.8, 40.25) | 1.1 |

The current Edge.Cuts set contains these three circles; the former rear guide at (111.3, 59.33) is not an Edge.Cuts circle in this board.

A lone open Edge.Cuts segment at X = 97.2, Y = 37.7–45.35 was removed during the clean-up because it was not part of a closed cutout.

### Initial Fusion right-edge position (superseded by the owner's current cutout)

The module follows the saved Fusion X placement: camera centre X = 123.3 mm, bracket X = 115.3–131.3 mm, board right edge X = 140.3 mm. The bracket/cap is therefore 9 mm inboard of the right edge. The right-hand front guide pin is at X = 138.3 mm, only 2 mm from the edge (0.9 mm of material outside the 2.2 mm relief). That guide pin is the limiting feature: moving the module farther right would push it off the board. A smaller bracket-to-edge gap would require changing the Fusion guide-pin X offset (+15 mm from the camera centre) or turning the right guide feature into a corner notch.

### Retraction / extension intent

- Retracted: the top edge of the camera cap is intended to sit colinear with the KiCad top edge, Y = 23.33.
- Extended: the cap/head assembly moves outward 8 mm (negative KiCad Y). The head clears the notch and the bracket tabs remain on the PCB top surface.
- The cutout depth is set by the retracted bracket lip and camera head, not by the 8 mm travel. The current Fusion assembly shows a larger envelope/travel; the 8 mm figure is the owner requirement and must be enforced by the mechanism stop.

### Caveats

- The Newhaven TFT/touch FFC tail position is taken from the Rev 4 drawing; confirm the supplied sample contact face and tail offset before freezing J61/J62.
- **13 November J61/J62 review.** The owner confirmed the screen faces outward over U1 and the tails exit toward the keys. A simple return into the key-facing sockets flips both contact faces up. With J61 as the lateral datum, the TFT pin order is reversed and the touch tongue projects to X 114.15 mm, 50.65 mm right of J62. The panel pose and cable bend still need a registered, unpowered dry fit before a connector move or adapter can be chosen. [Drawing analysis, pad maps and renders](../hardware/validation/j62-orientation-20261113/README.md)
- The camera bracket and guide-pin positions are nominal Fusion geometry. Verify the printed bracket, actual pin diameter, and camera sample before release.
- If full holes are preferred for the two front guide pins, move the camera module about 1.2 mm inboard (+Y) so the holes are fully inside the board; the cap will no longer be exactly colinear when retracted.
- The display/camera stack, FFC bend radii, Z clearance, and the 8 mm stop are not qualified by this edit.

## Verification performed

- Historical 9 November check: `kicad-cli pcb drc` (KiCad 10.0.5) reported 45 manufacturing findings, 499 unconnected items and 1 schematic-parity finding; the board was unrouted. Superseded by the 11 November routed-board result: **0 DRC findings, 0 unconnected items, 0 parity findings**. The board outline is unchanged and closed.
- The 49 locked switches are unchanged. J1 and SW54 remain locked at their existing positions.
- `hardware/tools/verify_schematic_layout_inputs.py`: 246 components / 246 footprints / 709 pin memberships / 201 nets; default ERC 0/0; expanded ERC 0/3.
- Full board PDF/PNG render: `C:\Users\michael\AppData\Local\Temp\popcalc_connectors.pdf` and `.png` (temporary review artefacts); persistent copies in `hardware/validation/connector-placement-20261109/`.
- Historical 9 November PCB SHA-256 after the outline clean-up: `B8ADBB5348E57D2BD75D8242541EA7945C2C91A735091875D25BD5883FB763E2`; the current routed-board hash is in the 11 November update above.

The earlier Quilter jobs `6af227c227e5a51dd6530eef`, `6af2487e9d195808d04dfe89`, `6af2c42cdb018c21260eb617` and `6af37f6adb018c21260eb6f5` all predate the routed camera-Hall board and are stale. The 11 November board was completed locally and has not been submitted to Quilter; if an external review is wanted, start a fresh job from the current `hardware/popcalc.kicad_pcb`. Do not reuse the old candidate.
