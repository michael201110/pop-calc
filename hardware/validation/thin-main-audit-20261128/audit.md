# Thin main board audit — 28 November 2026

**Verdict: PASS for CAD and first-article fabrication, with conditions. Not hardware-qualified.**

## Identity

| Item | Value |
|---|---|
| Board | `hardware/validation/thin-redesign/pcb/popcalc.kicad_pcb` |
| Board SHA-256 | `2032f65029f726a40865272fcf1f311cde4e0c88902b75e61f07bd82f3e634f2` |
| Schematic | `hardware/validation/thin-redesign/pcb/popcalc.kicad_sch` |
| Package | `hardware/fabrication/thin-main-first-article/` |
| Package zip | `hardware/fabrication/popcalc-thin-main-first-article.zip` |
| Zip SHA-256 | `b0383ef4241a72a995f9cb32e84c57252a31fa284a86330965072c41d9b8148e` |
| Checked with | KiCad 10.0.5, 28 November 2026 |

The root `hardware/popcalc.kicad_pcb` is a **different, older Rev1 board** (25 November, SHA `d035c505...`). The first-article package and its `check/board-sha256.txt` correctly point to the thin-redesign board above. Do not fabricate from the root board for this package.

## Verification results

| Check | Result | Status |
|---|---|---|
| Fresh PCB DRC, all severities + schematic parity | 0 violations, 0 unconnected, 0 parity | PASS |
| Fresh schematic ERC | 0 violations | PASS |
| Package DRC / ERC records | Both 0; dated 28 November | PASS |
| Board SHA vs package `check/board-sha256.txt` | Exact match | PASS |
| Board SHA vs `release-counts.json` | Exact match | PASS |
| Package zip SHA | Matches `.sha256` | PASS |
| Package inventory | 30 files; 12 Gerbers, 2 drill, IPC-D-356, front/back PDFs, BOM/CPL | PASS |
| `tools/check_first_article.py --json` | 236 placements, 57 quote/consignment, 19 print meshes, 12 Orca projects, 6 firmware images, `physical_tests_run: false` | PASS / boundary |

## Board metrics

| Metric | Value |
|---|---|
| Outline | 85.05 × 163.75 mm; closed, 3 holes |
| Layers / thickness | 4 copper layers; 1.0192 mm encoded |
| Footprints | 251 |
| SMD / THT | 237 SMD; 0 THT |
| Sides | 244 front footprints; 7 back |
| SMD sides | 230 F.Cu; 7 B.Cu |
| Key switches | 49 (`SW1`–`SW49`) |
| Pads / nets | 872 pads; 207 nets |
| Tracks / vias / zones | 5,878 tracks; 646 vias; 4 zones, all filled |
| Fiducials | 3: F.Cu r=0.5 mm, F.Mask r=1.0 mm at (60,30), (60,183), (138,184) |
| Camera guide holes | r=1.1 mm at (99.8,41.25), (137.8,30.6), (137.8,40.25) |

## Assembly and package consistency

| Check | Result |
|---|---|
| CPL rows | 236 |
| CPL sides | 229 Top + 7 Bottom |
| CPL vs board placement | 0.000 mm / 0.000° maximum error on all 236 rows; layers match |
| BOM | 63 lines / 236 references |
| CPL designator set vs BOM | Exact match |
| Board SMD placements vs CPL | Exact match after excluding `J60` (hand land) |
| Catalogue / consignment | 179 catalogue refs / 57 quote-or-consignment refs across 6 lines |
| Bottom-side refs | `U16`, `R100`, `U15`, `J2`, `C100`, `C101`, `C102` |
| `J2` | B.Cu at (63.5, 87.0); pad 1 `PACK_CONN_P`, pad 2 `GND`, pad 3 `PACK_NTC` |
| `D50` | F.Cu at (96.6, 26.5), rot 90°; pad 1 GND at Y=27.325, pad 2 `EXAM_LED_A` at Y=25.675 |
| `J60` | 15-pad camera solder-down land at (120.6, 49.5); absent from BOM/CPL by design |
| `J61` | Omron XF2M-4015-1A, 40-pin, at (89.8, 74.5), rot 0° |

### J61 display-adapter mapping

The board matches the passive-flex table in the thin-redesign README:

| J61 pin | Board net | Function |
|---:|---|---|
| 1 | `LCD_IOVCC_1V8` | 1.8 V IOVCC |
| 5 | `PANEL_RESET_1V8_N` | conditioned reset |
| 8, 36 | `LCD_TFT_VDD` | VCI 3.0 V |
| 21 / 22 | `DSI_CLKN` / `DSI_CLKP` | DSI clock |
| 24 / 25 | `DSI_DATAN1` / `DSI_DATAP1` | DSI data 1 |
| 27 / 28 | `DSI_DATAN0` / `DSI_DATAP0` | DSI data 0 |
| 39 / 40 | `LCD_LED_A` / `LCD_LED_K` | backlight anode / cathode |
| 6, 7, 9, 14–20, 23, 26, 29, 37 | `GND` | ground |

J61 pin 12 remains the 3.3 V host reset into the onboard buffer; the display flex is intended to omit pin 12, as documented. This is correct on the board and consistent with the README.

### J60 camera land

The 15 J60 pads retain the camera interface: GND, CSI D0/D1 pairs, CSI clock pair, `CAM_ENABLE`, `CAM_I2C_SCL/SDA`, and `CAM_3V3`. Pin 12 remains unconnected. This matches the documented hand-termination plan; it is not a connector placement.

## 3D-model coverage

- 236 / 236 CPL placements have a 3D model.
- 15 intentionally unmodeled features: `JP1`, 13 test points, and `J60`.
- **J61 uses a Hirose FH12-40S-0.5SH proxy**, not the exact Omron XF2M-4015-1A body. The package README already says to use the Omron drawing for exact geometry.
- **J2 uses a JST GH `SM03B-GHS-TB` proxy**, not the exact ADH `BM03B-ADHSS-GAN-ETB(HF)` body.
- Mechanical clearance, latch access, and connector height therefore still need the exact drawings or physical samples.

## Findings and conditions

| Severity | Area | Finding | Action |
|---|---|---|---|
| WARN | Release boundary | `hardware_qualified: false`; no physical board, continuity, thermal, EMC or display test has been run | Build and qualify the first article before release |
| WARN | Assembly | 7 bottom-side placements, including J2 and the display regulator/reset parts | Obtain a two-sided assembly quote; confirm bottom-side rotation, feeder access and a second pass |
| WARN | Mechanical | J61 and J2 3D bodies are proxies | Check exact Omron and JST drawings/samples for height, latch sweep and cable access |
| WARN | Camera | J60 is a bare hand-soldered land with no model or strain relief | Qualify the soldering process, flex retention and CSI performance |
| WARN | Documentation | `hardware/validation/thin-redesign/checks/drc.json` and `erc.json` are dated 26 November; `electrical-delta.json` names older board hash `d035c505...` | Refresh or remove the stale checks; the package `check/` folder is current |
| WARN | Supplier | Controlled-impedance stackup, coupon, assembly availability and JLC CPL upload acceptance remain unconfirmed | Confirm the stack and assembly quote before ordering |
| WARN | Battery | The LP356888 envelope is nominal; no finished protected pack, lead exit or continuous-current rating is selected | Confirm the finished pack and J2 harness before connecting a battery |
| INFO | DRC | DRC passes with four project-configured ignored classes: missing courtyard, tuning-profile geometries, footprint filter mismatch, footprint type mismatch | No footprint lacks a courtyard; the other classes are non-electrical project settings |
| INFO | Package integrity | No per-file `SHA256SUMS.txt`; integrity is via the package zip hash | Zip hash is valid; add a per-file manifest if individual files are distributed |
| INFO | CPL format | JLCPCB CPL has the minimal `Designator,Mid X,Mid Y,Layer,Rotation` header | Verify the uploader accepts it; `assembly/kicad-placement.csv` has the full `Ref,Val,Package,PosX,PosY,Rot,Side` form |

## Release boundary

The board is **electrically and geometrically consistent** with the package: 0 DRC/ERC/parity, exact CPL/BOM match, correct board hash, correct J61/J60 mappings, 49 keys, 3 fiducials, correct outline and camera holes. It is suitable for a **first-article fabrication/assembly order** after the supplier stackup and two-sided assembly conditions are confirmed.

It is **not** a qualified product: physical display/camera/battery tests, connector dry fits, bottom-side assembly inspection, and enclosure/thermal checks remain open.

## Evidence

- `drc.json`, `drc.rpt`, `erc.json` — fresh KiCad 10.0.5 reports in this folder.
- `board-audit.json` — machine-readable board/assembly checks.
- `top.png`, `bottom.png` — 3D renders of the audited board.
- `hardware/fabrication/thin-main-first-article/check/release-counts.json`
- `hardware/fabrication/thin-main-first-article/check/board-sha256.txt`
- `hardware/fabrication/thin-main-first-article/README.md`
- `hardware/validation/thin-redesign/README.md`
