# Front-side assembly validation

29 November 2026

| Main board | SMT placements | Board footprints | KiCad results |
|---|---:|---:|---|
| Thin handheld archive | 236 front, 0 rear | 251 front, 0 rear | [DRC and parity](../../fabrication/thin-main-first-article/check/drc.json) · [Schematic ERC](../../fabrication/thin-main-first-article/check/erc.json) · [Placement delta](../../fabrication/thin-main-first-article/check/placement-delta.json) |
| Rev1 bench | 231 front, 0 rear | 245 front, 0 rear | [DRC and parity](../../fabrication/rev1-20261129-single-sided/main/check/drc.json) · [Schematic ERC](../../fabrication/rev1-20261129-single-sided/main/check/erc.json) · [Placement delta](../../fabrication/rev1-20261129-single-sided/main/check/placement-delta.json) |

KiCad 10.0.5 reported zero DRC violations, zero unconnected items, zero schematic parity differences and zero ERC findings for either board. Both keep their four copper layers. The placement rule disallows footprints on B.Cu. Each Gerber package has a single front paste layer. The release checker verifies Rev1's PCB, placements and package. The thin package remains the record of the V7 layout.

J2 moved to the front of both boards. U15, U16, C100–C102 and R100 moved to the front of the thin board. The board comparison verified the existing pin nets and all copper outside the rerouted nets. The connector-to-fuse feed is now 0.60 mm wide. J60 is still hand-terminated on the thin board.

## Battery cable and case fit

J2 sits at KiCad X 61.880 mm, Y 86.100 mm, with 0° rotation. Pin 1, pack positive, is toward the display at Y 84.800 mm. Pin 2 is ground and pin 3 is the thermistor. Mate the JST ADH plug from above with the cable exit toward the left board edge. Route the leads over that edge to the battery bay. [JST ADH drawing](https://www.jst-mfg.com/product/pdf/eng/eADH.pdf) · [Pack and harness requirements](../../docs/battery-selection.md)

The V7 thin-board 3D check used seven new populated PCB component shapes and the V7 sleeve, both caps, LCD, display flex, keypad retainers and 49 stems at 0.00, 0.20 and 0.40 mm travel. The nominal mated connector clears the nearest moving stems by 2.25 mm. The 26 AWG harness model uses 0.98 mm insulation diameter and 1.40 mm centerline bends. The CAD clearances for each lead are **0.015 mm to the mounted J2 header** and **0.410 mm to the PCB edge and sleeve**. The header gap is sensitive to wire diameter, connector seating and manufacturing tolerances. Verify fully latched insertion, bend radius, strain relief and pack dimensions with the supplier harness and a physical print. [Moved-part clearance](fit-parts.json) · [Harness clearance](fit-battery-harness.json) · [Harness STEP](battery-harness-front-j2.step)

The wake pill extends 1.18 mm past the sleeve. The latest populated PCB STEP gives 0.2358 mm nominal clearance from D50 to the clear exam light guide. [Slim PCB STEP](../thin-redesign/fit/popcalc-thin-main-top-bar.step) · [Exam optics proof](../../mechanical/print-v7-exam/exam-optics-checks.json)

The seven moved PCB packages cleared the V7 sleeve at all 96 sampled straight insertion positions. A separate sweep showed that a pre-wrapped lead bundle catches the sleeve guides. Slide the populated PCB in from the USB-C end with the harness, cap, key collars and optical guide out. [PCB insertion](front-part-insertion.json) · [Pre-wrapped lead sweep](battery-lead-insertion.json)

With the PCB seated and the SW1 and SW4 openings bare, the nominal 4.30 × 5.70 × 1.90 mm plug envelope clears a path through SW1 and under the face to J2. Two 1 mm blunt pusher tips can reach the top of the plug through SW1 and SW4. The tested path uses 59 sampled positions and the two pusher axes. Keep the pack outside the sleeve for the first dry fit and verify the cable can be routed through the left gap and serviced without straining the connector. [J2 access proof](j2-service-access.json)

## Fusion interference check

Fusion version 4 retains the 25 named parameters, 94 fully constrained sketches and all 49 keys. The rerun found no cross-group intersection on the PCB-to-case, PCB-to-battery or battery-to-case pairs. It found overlaps on three of the 11 checked interfaces. [Fusion results](fusion-clearance.json)

| Contact | Overlap | First-article check |
|---|---:|---|
| Display flex at J61 | 20.08519 mm³ | The KiCad model is a Hirose FH12 proxy for the specified XF2M-4015-1A rotary backlock. Check insertion depth, flatness and latch operation with the actual XF2M connector and flex sample. [XF2M drawing](https://www.aratas.com/system/files/datasheet_pdf/G146-E1.pdf) |
| PET display trim at the sleeve | 0.000518 mm³ | Check that the thin trim sits flat at the window edge. |
| SW45 TPU retainer at the sleeve | 0.127015 mm³ | Fit the corner retainer with its relief toward the USB-C end and verify free return through the complete key stroke. |

## Build and verification

- [Thin board package](../../fabrication/thin-main-first-article/README.md) and [Rev1 bench package](../../fabrication/rev1-20261129-single-sided/RELEASE.md)
- [Complete V7 Fusion archive](../../mechanical/fusion360/V7/README.md)
- [First-article procedure](../../../docs/first-article-release.md) for dry fit, electrical bring-up, display and camera flexes, exam visibility and charge qualification

Run the release checker with `python tools/check_first_article.py --json`. The digital release checks and nominal fit precede physical testing. Keep JP1 open during first-article bring-up.

## Repository audit follow-up

The local Git baseline records the previous checkout. The current handoff and hardware index link to the release boards, populated models and self-contained V7 archive. The workspace checker verifies the tracked SHA-256 manifest and local Markdown targets. Historical notes preserve the original names of evidence files omitted from the curated checkout. [Copy provenance](../../../COPY_MANIFEST.md) · [Current handoff](../../../docs/AI_HANDOFF.md)

The cleanup moved 248.8 MB of generated build outputs and editor history to the local offload drive. Exact duplicate assets share 54.9 MB of storage on the Windows volume. Git keeps its own history and the V7 archive remains in the project.
