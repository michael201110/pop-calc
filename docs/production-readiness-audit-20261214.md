# Production-readiness audit · pop!calc Rev2 Direct · 14 December 2026

> This audit covers the board before the [Economic changes](REVIEW.md). Recheck its findings against the current revision before ordering.

**Verdict: not production-ready.**

Rev2 Direct is a carefully documented engineering prototype. Its native KiCad checks are clean, and most of the process gates are already written down in the project docs. It is **not** a production release: the layout violates several datasheet placement requirements, the fabrication data breaks published JLCPCB limits, three items still require hand soldering, and first-article, impedance, thermal, EMC/ESD, battery, firmware and supply-chain qualification are all outstanding.

Do not release this revision to volume production or order a production panel from it. A prototype build is reasonable only after the P0 items below are fixed or formally waived.

## Scope and method

- Read the active project, all ten schematic sheets, the assembly register, the prototype/startup/first-try/JLC/depth documents, the firmware pin plan and the relevant TI/JLC/Waveshare material.
- Independently ran KiCad 10.0.5 DRC with `--refill-zones --all-track-errors --schematic-parity --severity-all`, ERC with `--severity-all`, netlist export and front position export on a copy of the source.
- Generated Gerbers, Excellon drill files and a board-statistics report; parsed the board with the KiCad `pcbnew` Python API; reviewed copper/mask/paste/silkscreen plots and 3D renders.
- Re-ran DRC with a temporary `.kicad_dru` containing JLCPCB's published 4-layer limits (hole clearance, hole-to-hole, edge clearance, pad annular, silk/text) to expose DFM violations that the project's own 0.25 mm/0.2 mm rules do not catch.
- Cross-checked the netlist and firmware pin plan; measured placement distances and routed lengths; checked the critical blocks against the supplied datasheets.

## Verified baseline

| Item | Result |
|---|---|
| Board SHA-256 | `60a7e9374ac910a5348e0b3e7fdb94a1b68d3b64f5baacef84d525faf96a42d1` — matches the docs |
| KiCad DRC | 0 violations, 0 unconnected, 0 schematic-parity issues, no ignored checks |
| KiCad ERC | 0 findings, no ignored checks |
| Board | 85.0 × 163.7 mm, 1.0192 mm, 4 copper layers, 1 oz outer / 0.5 oz inner |
| Footprints / vias / tracks | 257 front, 0 rear; 718 through vias; 5,371 routed segments |
| Assembly | 236 machine placements + U1 hand-fitted; J60 DNP; 237-row purchasing register |
| Fiducials / test points | 3 global 1 mm/2 mm fiducials; 13 test points |
| Drill data | 722 plated holes (718 vias + 4 slots), 2 NPTH |
| Netlist / BOM | 252 components, 200 nets; no MPN mismatch in the 237 register rows |
| Review plots | Front/back 3D, F.Cu, In1.Cu, In2.Cu, B.Cu, F.Mask, F.Paste, F.SilkS inspected |

## Blocking findings (P0)

| ID | Finding | Evidence | Required action |
|---|---|---|---|
| P0-01 | **J1 USB-C NPTH locator holes violate JLCPCB hole-to-copper clearance.** | JLC-rule DRC: actual 0.2187 mm vs 0.254 mm at the two 0.65 mm NPTH holes against J1 GND pads A1/A12/B1/B12 (4 violations). | Move the locator holes, reduce/reshape the GND pads, or obtain a written fab waiver and evaluate drill breakout. |
| P0-02 | **Two GND vias violate JLCPCB via-to-via hole clearance.** | actual 0.2091 mm vs 0.254 mm at (125.25, 77.8) and (125.42, 78.28). | Move one via; re-run DFM. |
| P0-03 | **A via violates JLCPCB copper-to-edge clearance.** | actual 0.270 mm vs 0.3 mm: via `/LCD_BL_PWM` at (102.224, 61.52) near the internal edge at y = 61.0. | Move the via inward or adjust the cutout; verify all edge clearances at 0.3 mm. |
| P0-04 | **J1's 0.6 mm plated slots are below JLCPCB's published 0.65 mm minimum metallised-slot width.** | Drill file: 0.6 mm × 1.7/1.4 mm G85 slots. | Obtain explicit slot-process approval; otherwise change the connector/footprint or use a different fab. |
| P0-05 | **Paste is printed on J1's plated through-slot shell pads.** | J1 `SH` pads include `F.Paste`; F.Paste Gerber includes them. | Confirm a stencil process that supports paste on PTH slots, or remove paste/use a different shell attach process. |
| P0-06 | **The GND/+3V3 zone thermal-relief gap is 0.0254 mm, far below JLCPCB's 0.09 mm copper spacing.** | Project defaults and zone blocks use `thermal_gap 0.0254`; no DRC rule checks same-net thermal gaps. | Increase the relief gap to a manufacturable value or accept that the relief may close; re-run CAM. |
| P0-07 | **U4's exposed thermal pad is thermal-relieved and has no thermal vias.** | U4 pad 10: `zone_connection -1`, main GND zone `pad_connection 1`, no via inside the 1.8 × 0.35 mm pad; nearest GND via 1.65 mm. U4 is the 3.3 V/2 A regulator. | Make the pad solid-connected and add thermal vias (with plug/cap) or prove junction temperature at 2 A in the enclosure. |
| P0-08 | **U5/U6 load switches have no local input/output capacitors and are far from their loads.** | U5.6→C19.1 = 63.74 mm; U5.6→J60.15 = 37.68 mm; U6.6→C21.1 = 37.56 mm; U6.6→J61.6 = 93.97 mm; U5.1→nearest 1 µF +3V3 cap = 40.75 mm; U6.1→nearest cap = 18.21 mm (100 nF). TPS22919 layout guide requires CIN/COUT close. | Re-floorplan U5 near J60 and U6 near J61; add local 1 µF input and output caps at each switch; shorten the switched rails. |
| P0-09 | **The display 3.0 V LDO U7 is 184.6 mm from its load.** | `LCD_TFT_VDD` net length 184.622 mm; U7 at (106.2, 179.4), J61/U15 at y≈50–54; U6 is also at y≈149. | Move U6/U7 to the display end (or prove transient/stability with the remote load). |
| P0-10 | **U17's 2.93 V supervisor threshold is below the ESP32-P4 module's 3.0 V recommended minimum.** | TLV803EA29DBZR nominal 2.93 V; modeled 2.897–3.034 V; ESP32-P4 recommended VDD min 3.0 V. | Change to a ≥3.08 V supervisor (e.g. TLV803E 3.08 V) or obtain module-vendor confirmation and measure the module at 2.9 V. |
| P0-11 | **The MIPI/DSI signal-integrity evidence is geometric only.** | Total pair lengths are matched, but DSI CLK P/N have 12.0 mm vs 9.574 mm on In2.Cu (2.426 mm layer-exposure difference); CSI clock F.Cu exposure differs by 0.776 mm. The project has no diff-pair definitions or gap/uncoupled-length rules. The JLC order had impedance control off; no coupon. | Define the pairs in KiCad, simulate the actual stack, add an impedance coupon, and measure eye/timing on the first article. Equal length alone is not electrical skew. |
| P0-12 | **U4 uses a custom mixed NSMD/SMD footprint with F.Cu-only pads and graphic F.Mask/F.Paste polygons.** | `popcalc:Texas_RNM0015A_TPS63070_2.5x3mm`; 15 real pads on F.Cu only; all mask/paste apertures are `fp_poly` graphics; description says "source stencil 0.125 mm … assembly approval separate." | Obtain assembler approval of mask/paste/stencil and first-article X-ray; consider a standard footprint and 0.12 mm stencil. |
| P0-13 | **Production still depends on hand-soldering three items plus manual state changes.** | U1: 88 pads, no paste, excluded from placement; J60: 15-pad flex, DNP, hand-soldered; MP1/MP2: hand-soldered motor wires; JP1: solder bridge; JP3: shunt; SW53: RUN state. | Qualify a repeatable hand/semi-automated process with fixtures and inspection, or redesign for connectors/automated assembly. |
| P0-14 | **The 2.5 A fuse does not protect the 2 A-rated pack.** | F1 = 045102.5MRL 2.5 A; chosen pack max continuous 2 A, PCM overcurrent 4–4.5 A; 2 A at 3.3 V can pull ≈2.67 A from a 2.9 V cell at 85% efficiency. | Re-do the power budget, limit simultaneous loads/firmware, or fit a lower-rated fuse and confirm pack protection coordination. |
| P0-15 | **The product-level BOM is incomplete.** | The 237-row register is a mainboard PCBA BOM. It omits the JP3 shunt, display, camera module/flex, battery/harness, motor, speaker, key mechanisms, enclosure, mounting hardware and mating harnesses. | Create a product BOM/AVL; add the shunt and all harness/mechanical parts; confirm second sources. |
| P0-16 | **No first article, production test, qualification or compliance evidence exists.** | Docs explicitly say no physical board has been tested, no fabrication package was issued, no stock reserved. No EMC/ESD, thermal, battery, drop, life or regulatory evidence in the tree. | Build and qualify a first article; write ICT/FCT; run thermal, EMC/ESD, battery, drop/life and regulatory programs before release. |

## Major findings (P1)

| ID | Finding | Evidence | Required action |
|---|---|---|---|
| P1-01 | U17 has no local 100 nF decoupling. | Nearest +3V3 cap is C1 10 µF at 6.1 mm; nearest 100 nF is C68 at 6.37 mm. | Add 100 nF at U17 VDD/GND. |
| P1-02 | U9 backlight output capacitor C59 is 8.35 mm from the switch/diode. | C59 at (112.0, 81.15); U9 at (121.0, 79.0); boost output loop is long. | Move C59 to the diode cathode/U9 output; keep the loop small. |
| P1-03 | Several high-impedance control nets are very long and their dividers are split. | `REG_EN` 134.4 mm; `P4_EN` 186.3 mm; `PACK_NTC` 117.0 mm; `CHG_DISABLE` 74.2 mm; `USB_EN2` 123.9 mm; `REG_PFM` 42.8 mm; `REG_PG` 86.4 mm; `BAT_SENSE` 158.7 mm. R33→U4.EN 27.7 mm, R34→U4.EN 86.9 mm; R8 is 119 mm from U1.EN. | Move dividers/pull-ups/filters to the IC pins; add RC filtering on TS/CE/EN as appropriate. |
| P1-04 | No system-level ESD protection on the keypad matrix, side button, USB CC, C6 UART, battery or bench connectors. | Only USB D+/D−/VBUS has U3 USBLC6. No TVS arrays on the 49-key matrix, SW54/GPIO36, CC1/CC2, J4 or J2/J3. | Add TVS/RC protection and run IEC 61000-4-2 testing. |
| P1-05 | No reverse-polarity protection on the bench input J3. | J3 pin 1 feeds BENCH_3V3 directly through JP3; no series FET/diode/fuse. | Add reverse-polarity/overvoltage protection or key the bench fixture. |
| P1-06 | No user-accessible power switch or charge-status indication. | SW53 is an internal regulator disconnect; SW54 is only a GPIO request; BQ24074 CHG/PGOOD are unconnected. | Add a soft power latch/external switch and a charge/status LED or firmware-visible status. |
| P1-07 | The external 64 MiB flash has long, uncontrolled SPI traces. | FLASH_CLK 73.6 mm, CS 160.7 mm, MISO 137.7 mm, MOSI 89.5 mm; no SI/length/timing validation. | Validate at the intended SPI clock; add series termination if needed. |
| P1-08 | U1 VO4 and GPIO54 are unconnected on the carrier, while firmware relies on them. | U1 pad 66 VO4 is no-connect; pad 82 GPIO54 is no-connect; firmware acquires LDO4 at 1.8 V and drives GPIO54 as the C6 reset. Module R74 is marked NC. | Confirm the module's internal VO4/VDD_IO_5 and GPIO54/C6-reset connections; add a VO4 test point/cap if required. |
| P1-09 | Only three global fiducials; no local fiducials for the 0.5 mm J61/U4/U1 areas. | FID1–FID3 only; J61 is 0.5 mm pitch; U4 is 0.5 mm pitch. | Add local fiducials or obtain assembler approval for global-only alignment. |
| P1-10 | Silkscreen text is below JLCPCB's published minimum and functional labels are missing. | `EXAM` is 0.8 mm/0.12 mm; many refdes are 0.8 mm/0.1 mm; test-point silk clearance 0.14 mm vs 0.15 mm; no connector/polarity/revision labels. | Increase text to ≥1.0 mm/0.15 mm; add connector labels, pin-1 marks, board revision and serial area. |
| P1-11 | The battery path is long. | PACK_P total 216.1 mm; J2→U2 BAT 60.1 mm; at 2 A the IR drop/power loss is significant. | Move the charger/regulator closer to J2 or widen/copper-fill the battery path; measure. |
| P1-12 | Motor LDO U10 thermal margin is poor at 5 V input, and there is no current sense/stall feedback. | MCP1700 SOT-23, (5.5−3.0)×0.2 A ≈0.5 W; DRV8837 has no current sense; firmware relies on Hall/time. | Measure run/stall current at 5 V; add current limit/sense or thermal protection. |
| P1-13 | Class-D speaker outputs are unfiltered. | SPK_P/SPK_N go directly to J64. | Add ferrite/LC filtering as needed and run EMC pre-scan. |
| P1-14 | Solder-mask expansion is 0. | `pad_to_mask_clearance 0`, `solder_mask_min_width 0.1`. | Confirm JLC's mask compensation on 0.5 mm-pitch parts; consider 0.05 mm expansion. |
| P1-15 | Fabrication outputs have cleanup issues. | PTH drill file has duplicate 0.300 mm tools T1/T2 (0.3000/0.3003 vias); generated Gerber job says `ImpedanceControlled: true` while the order says impedance control off; package includes User/Eco/Fab/Courtyard layers. | Merge drills, align the impedance flag with the order, and issue a clean production layer set. |
| P1-16 | The fixed 366–483 mA USB input limit is applied before enumeration. | R37/R1 strap; docs acknowledge the legacy-hub residual risk. | Verify USB compliance or add source negotiation/soft-start. |
| P1-17 | No external reset/boot access is defined for production. | SW50/SW51 are internal 0.65 mm tactiles; USB Serial/JTAG is the programming path. | Define a production programming/recovery fixture and access. |
| P1-18 | No charge-status output is available to the user or firmware. | BQ24074 CHG/PGOOD unconnected. | Connect one status signal to a GPIO/LED or document a test-only pad. |
| P1-19 | The board has no dedicated PCB mounting holes. | Only J1 NPTH locators and routed cutouts; enclosure supports only. | Confirm the enclosure retention method and add mounting features if needed. |

## Minor findings (P2)

| ID | Finding | Action |
|---|---|---|
| P2-01 | `.kicad_dru` contains duplicate MIPI skew rules (lines 71–76 and 79–84). | Remove duplicates. |
| P2-02 | No netclasses or diff-pair definitions; rules are per-net hard-coded. | Add power/high-speed/diff-pair classes. |
| P2-03 | Project title/comment still says "portable prototype" and "controlled impedance and assembly review pending." | Update only after the gates close; the current wording is honest. |
| P2-04 | No board revision/part number/date code on silkscreen. | Add revision and serialisation area. |
| P2-05 | No assembly drawing, fab drawing, test procedure or CAM approval in the tree. | Add to the release package. |
| P2-06 | No panelisation; JLC adds rails. The narrow top-right extension may need support. | Review the panel with CAM. |
| P2-07 | No second-source/AVL data; several JLC codes are Extended/low-stock. | Add approved alternates and allocation. |
| P2-08 | The U1/J60/MP1/MP2 hand-solder operations have no work instructions or inspection criteria in the tree. | Add process sheets and acceptance criteria. |
| P2-09 | The battery/NTC curve is not an approved purchasable part. | Complete pack qualification. |
| P2-10 | No firmware release/hardware test; camera/display/battery paths are deliberately blocked. | Complete bring-up and release firmware. |

## What passes

- Native KiCad DRC, schematic parity and ERC are clean with no ignored checks.
- Four copper layers, front-only assembly, 257 front footprints, 0 rear, 718 standard through vias and 5,371 routed segments.
- Board hash matches the documented revision; 236 machine placements match the register; no MPN mismatch in the 237 register rows.
- Stackup matches the 1.0 mm JLC04101H-3313 class (0.0994 mm prepreg, 0.7 mm core, 1 oz/0.5 oz).
- Three 1 mm/2 mm global fiducials; 13 test points; J60 correctly DNP; U1 correctly excluded from machine placement.
- Netlist-level review of the main blocks found no polarity/topology error:
  - USB-C CC 5.1 kΩ, USB data ESD, VBUS/charger path.
  - BQ24074 charger, ILIM/ISET/TMR/TS/CE/EN, battery monitor.
  - TPS63070 feedback/enable/VAUX/PG, 1.5 µH inductor, output capacitance.
  - TPS22919 camera/display switches, QOD.
  - MCP1700 3.0 V/1.8 V LDOs, DRV8837 motor driver, TMAG5231 push-pull Halls.
  - MAX98357A audio, TPS61169 backlight, W25Q512 flash straps.
  - TCA9517 I2C buffer, TLV803E supervisor, SN74LVC1G07 reset buffer.
  - 7 × 7 keypad matrix with per-key diodes; correct row/column pull-ups.
- MIPI total copper lengths are within the project's 0.254 mm geometric skew gate; USB is Full-Speed; RF is a short 50 Ω feed.
- The documentation is unusually thorough and already lists most of the remaining physical, supply and mechanical gates.

## Gate decision

| Gate | Status | Reason |
|---|---|---|
| Design freeze | **FAIL** | P0 layout/thermal/design items, especially U4/U5/U6/U7/U17 and the MIPI/DSI evidence. |
| Fabrication release | **FAIL** | JLC DFM violations, 0.6 mm slots, PTH paste, 0.0254 mm thermal gaps, no impedance coupon/CAM approval. |
| Assembly release | **FAIL** | U1/J60/MP1/MP2 hand-solder, U4 custom footprint/stencil, JP3 shunt missing, no first-article process. |
| First article | **NOT STARTED** | No physical board, no measurements, no thermal/EMC/ESD/battery data. |
| Production qualification | **NOT STARTED** | No ICT/FCT, reliability, compliance, yield or supply allocation. |
| **Overall** | **NOT PRODUCTION-READY** | The board is a prototype candidate, not a production design. |

## Minimum path to a production-ready revision

1. **Re-floorplan the power blocks.** Put U5 at J60 and U6 at J61; put U7 at J61; add local CIN/COUT at U5/U6; move U4's EN/PFM/PG dividers to U4; move R8/C8 to U1/U17; move R33/R34, R37, R3 and R35/R32 next to their ICs; consider moving U401 near U1. Re-route the 3.0 V display rail and the camera rail.
2. **Fix the DFM items.** J1 locator holes, slots and paste; via-to-via and via-to-edge; thermal-relief gap; U4 solid thermal pad + vias/stencil; merge duplicate drills; align the impedance flag; clean the Gerber layer set.
3. **Close the signal-integrity question.** Define the MIPI/USB diff pairs, simulate the actual pressed stack, add an impedance coupon, and measure eye/timing/skew on the first article. Re-check DSI/CSI layer exposure, reference interruptions and return vias.
4. **Close the assembly question.** Qualify U1/J60/MP1/MP2 or redesign them for connectors/automation; obtain U4 footprint/stencil approval; add the JP3 shunt and a product-level BOM/AVL.
5. **Build and qualify a first article.** ICT/FCT, thermal (U4/U2/U10/U14), EMC/ESD, battery/charger/NTC, motor stall, display/camera, USB both orientations, drop/life.
6. **Release.** Revision-matched Gerbers, drills, BOM, CPL, assembly drawings, test procedure, serialisation, compliance file and supply allocation. Archive the release; do not ship loose previews.

## Reproduction

The independent checks used KiCad 10.0.5 at
`%LOCALAPPDATA%\Programs\KiCad\10.0\bin`.

```text
kicad-cli pcb drc --refill-zones --all-track-errors --schematic-parity --severity-all --format json -o drc.json popcalc.kicad_pcb
kicad-cli sch erc --severity-all --format json -o erc.json popcalc.kicad_sch
kicad-cli pcb export gerbers --output fab/ popcalc.kicad_pcb
kicad-cli pcb export drill --format excellon --drill-origin absolute --excellon-units mm --excellon-separate-th --generate-map --map-format gerberx2 -o fab/ popcalc.kicad_pcb
```

The JLC-limit re-check added these rules to a copy of `popcalc.kicad_dru`:

```text
(rule "JLC hole-to-hole 0.254" (constraint hole_to_hole (min 0.254mm)))
(rule "JLC hole clearance 0.254" (constraint hole_clearance (min 0.254mm)))
(rule "JLC copper edge 0.3" (constraint edge_clearance (min 0.3mm)))
(rule "JLC PTH pad annular 0.13" (condition "A.Type == 'Pad'") (constraint annular_width (min 0.13mm)))
(rule "JLC silk clearance 0.15" (constraint silk_clearance (min 0.15mm)))
(rule "JLC text height 1.0" (constraint text_height (min 1.0mm)))
(rule "JLC text thickness 0.15" (constraint text_thickness (min 0.15mm)))
```

Result: 6 hard JLC-rule violations (4 hole-clearance, 1 copper-edge, 1 hole-to-hole) before the silk/text rules; the silk/text rules add 31 `silk_over_copper`, 398 text-height/thickness findings (199 each) and 199 `silk_overlap` findings, mostly reference designators overlapping courtyards rather than actual copper openings.

## Bottom line

The board is not a careless design. The native checks are clean, the block-level topology is mostly sound, and the documentation is better than most prototypes. But “DRC-clean” is not “production-ready.” The current revision still needs a layout/DFM respin, an impedance and first-article campaign, a real assembly process, a product BOM, and qualification. Treat Rev2 Direct as a **prototype build candidate**, not a production release.
