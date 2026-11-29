# Manual-layout and schematic footprint handoff

> **Current state — 9 November 2026.** The board now has 246 footprints after the schematic update, and the stack is the JLCPCB 4-layer 1.0 mm JLC3313 allocation. The 199-footprint and 1.6 mm statements below are historical. The 49-key layout has been restored from `fixed-footprints.csv` and locked. The display, camera, motor, battery, bench-input, UART and RF connectors are now roughly placed and locked, and the pop-up-camera edge cutout and guide-pin features are added; see `connector-placement-and-camera-cutout.md`.

26 October 2026. **DESIGN IN PROGRESS.** All components currently drawn have footprints; the complete calculator schematic still has unresolved functional interfaces. This report supersedes the Quilter placement workflow and older nine-footprint-gap counts.

## Open these canonical files

- Project: `hardware/popcalc.kicad_pro`
- Root schematic: `hardware/popcalc.kicad_sch` (the existing ten-page hierarchy)
- PCB: `hardware/popcalc.kicad_pcb`
- Local library tables: `hardware/fp-lib-table`, `hardware/sym-lib-table`

The PCB contains **199 footprints**, with **49 aligned and locked keys** and **150 unlocked parts staged off-board** for the owner's placement. Every footprint is on F.Cu; SMT parts therefore share one assembly face. The four copper layers and full board setup are preserved at nominal 1.6 mm. The rectangular outline remains **85 × 163.5 mm**, at KiCad X55.3–140.3 / Y23.33–186.83 mm. No cutouts, tracks, vias or board copper zones were introduced.

The 44 previously compressed switch positions are corrected. Independent comparison with saved Fusion v12 reports 49/49 switch, opening and guide centre matches, within floating-point rounding. This closes XY alignment only; switch travel, Z tolerances and the battery conflict remain open. Fusion was not edited. Earlier imported populated-PCB/component envelopes must not be treated as the final manual placement.

`hardware/rev1/manual-layout/fixed-footprints.csv` records the locked positions. The adjacent staged list is a staging inventory, not a placement recommendation. J1 is deliberately staged; its case position is not frozen. Do not copy any Quilter candidate over this board.

## Footprint and circuit changes

| Reference | Implementation | Electrical / assembly conditions |
| --- | --- | --- |
| J2 | JST BM03B-ADHSS-GAN-ETB(HF); manufacturer-derived local three-pole land | Existing assignment retained: 1 protected PACK+, 2 GND, 3 pack NTC. Project-specific harness, not an assumed off-the-shelf battery pinout. ADHR-03V-S(HF) mate; SADH-002G-P0.2 contacts / AWG26 for the 3 A rating. Nominal mated height 1.9 mm; actual load, pack protection, insulation, NTC and fit remain unqualified. |
| J3 | JST BM02B-ACHSS-GAN-ETF; stock ACH land with mechanically unnamed reinforcement pads | 1 regulated 3.3 V bench input, 2 GND. ACHR-02V-S mate / SACH-003G-P0.2 contacts. 2 A rating requires AWG28. Never connect 5 V. Existing single-shunt source-selection policy remains. |
| J4 | JST BM03B-ACHSS-GAN-ETF; corresponding three-pole land | 1 target RX, 2 target TX, 3 GND. ACHR-03V-S mate. No power pin; 3.3 V UART only. Adapter backpower and mating access remain to test. |
| JP1 | Open solder jumper, 1.3 mm pitch, 1.0 × 1.5 mm lands | Exact measured copper gap 0.30 mm; no paste. Excluded from purchased BOM by the schematic flag. **Do not bridge it.** CE and GND remain distinct nets and charging stays hardware-disabled as drawn. The CSV retains an informational PCB-feature row. |
| SW50–SW52 | Panasonic EVP0AFB65, reusing the established local keypad land | Service reset / P4 boot / C6 boot. Nominal switch height 0.65 mm. No new processor GPIO assignment. Physical access, bounce and assembly tolerances remain unqualified. |
| R60 (new) | Yageo RC0603FR-07330RL, 330 Ω 1%, 0603 | Added between P4_EN and SW50's contact. C8 stays directly on P4_EN–GND and R8 retains the startup RC. At the explicitly assumed 3.6 V and 326.7 Ω corner, initial contact current ≤11.020 mA and resistor power ≤39.67 mW. These are conditional calculations, not measured supply limits or reset timing qualification. |
| SW53 | Littelfuse/C&K JS102011SABN, maintained gold-contact SPDT; matching JS102011SAQN package geometry | Correct actual terminal mapping: 2 common → REG_EN, 1 → GND, 3 NC. OFF in the grounded position, regulator bias enables the other position. Not a battery disconnect and not the side UI power button. Microamp contact reliability and mechanical fit remain unqualified. |
| D50 | Kingbright APT1608SGC green LED; exact manufacturer recommended local land | Pad1 cathode → GND, pad2 anode → existing R11 path. Two 0.8 × 0.8 mm rectangular lands, 0.85 mm gap. Existing nominal 1 kΩ resistor retained. Visibility and optical access need testing; this is an exam-request indicator, not exam-board approval or isolation evidence. |

New local symbols bind the three JST headers and open jumper to their exact compatible lands. Stock KiCad symbol definitions remain unchanged. The two ACH copies change only mechanical-pad names from MP to unnamed/no-net; their geometry, layers and model links are preserved. The new ADH land uses the manufacturer's mounting-side drawing. Body/courtyard envelopes are nominal, not a verified tolerance/assembly fit.

Sources: [JST ADH](https://www.jst-mfg.com/product/pdf/eng/eADH.pdf), [JST ACH](https://www.jst-mfg.com/product/pdf/eng/eACH.pdf), [Panasonic](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65), [Kingbright drawing](https://www.kingbrightusa.com/images/catalog/spec/apt1608sgc.pdf), [Yageo R60](https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-07330RL), [C&K JS family](https://www.littelfuse.com/products/switches/slide-switches/js), [C&K package drawing](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-js-series-datasheet?assetguid=aba42b08-0d2c-423b-813d-a2faa5a3bb14). Archived drawings, renders and exact recoverable originals are on D:.

## Executed validation

| Check | Result |
| --- | --- |
| Native KiCad | 10.0.5; saved board reloaded |
| Drawn physical references / assigned and loadable lands | 199 / 199; **zero missing footprints** |
| Native pad-to-symbol / current pad-net membership | Pass for every represented terminal |
| Netlist | 540 memberships, 171 nets |
| Allowed electrical changes | R60 added; SW50 contact moved behind it; SW53 changed to the correct SPDT terminal mapping and unused third terminal. Every other existing terminal/net membership preserved. |
| Schematic-to-PCB parity | **0 findings** |
| Default ERC | **0 errors / 150 warnings**, all isolated-pin labels |
| Expanded ERC | **0 errors / 150 warnings**, same category; local footprint filters/library matching pass |
| PCB DRC | **6 manufacturing violations / 470 unconnected items / 0 parity findings** |
| Keys | 49/49 match Fusion XY; all locked |
| Routing / vias / board zones | 0 / 0 / 0 |
| Rules / board setup / outline | Preserved; no global clearance relaxation |
| Visual review | Native SVGs inspected for the reset, OFF switch, indicator and bench connector. Corrected a new reset-resistor annotation overlap, then re-exported/reviewed. |

The six DRC violations are **four J1 hole-to-copper clearances** (0.1944 mm versus the 0.25 mm setting) and **two TPS63070 exposed-pad clearances** (0.15 mm versus the 0.20 mm rule). They are internal package/land constraints, not misplaced-key collisions. Do not resize manufacturer-derived pads or relax global rules to conceal them. Fabricator review and any narrowly scoped exception remain separate decisions.

Both BOM CSVs have 204 rows: 199 schematic references and five retained external placeholders. These are not 204 approved purchased parts. Unselected exact passive MPNs and device qualification gates remain even though every drawn symbol has a footprint.

## Actual remaining schematic closure

Footprint completion does **not** mean all intended calculator electronics have been drawn. Do not finish routing these subsystems from placeholder endpoints:

1. **Display:** the existing HOTHMI review is not the production connector/rail/backlight circuit. Confirm tail face/thickness and contacts1–5, panel maximum current, the 3.0–3.3 V VCI window, supply/dropout/sequencing and backlight limits. The 3.3067 V nominal converter output cannot be accepted as a direct VCI supply. Existing isolated proposals remain proposals.
2. **Camera:** the selected Seeed114992267 raw head lacks a verified connector/contact/rail contract. A Raspberry Pi camera pinout must not be substituted. Resolve its stationary carrier and moving flex before drawing the actual endpoint.
3. **Motor and endpoints:** the physical motor/screw, rail, driver, feedback/limit arrangement and fault/reset permission logic are not final production choices. Do not adopt one of the historical isolated proposals merely to fill the sheet.
4. **Side UI power request:** GPIO48 remains a reservation, not an implemented complete side-button/power-state circuit. SW53 is a separate internal maintained regulator inhibit.
5. **Battery/charge permission and power qualification:** the exact protected605090 pack/NTC characteristic, load limits, effective regulator capacitance and thermal/current limits remain unresolved. JP1 remains open. The rear-shell battery fit issue was not altered.

The 150 ERC isolated-pin-label warnings remain visible; they were not suppressed or replaced by fictitious loads. The overall schematic goal remains **PARTIAL** until the missing interfaces can be implemented from valid electrical information.

## Evidence and reproduction

Exact originals and intermediate receipts: `D:/popcalc-offload/manual-layout-handoff-20261026/` and `D:/popcalc-offload/schematic-footprint-closure-20261026/`.

Final source-bound results: `D:/popcalc-offload/schematic-footprint-closure-20261026/release-checks/`. The small current result/placement summaries are copied into `hardware/rev1/manual-layout/`.

```powershell
# Read-only validation of this unrouted, staged handoff; use a fresh output folder.
python hardware/tools/validate_manual_layout.py --output D:/popcalc-offload/manual-layout-recheck-NEW
python hardware/tools/phase27_keyboard_alignment.py --assert-aligned --output-dir D:/popcalc-offload/keyboard-recheck-NEW
& 'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe' pcb drc --format json --schematic-parity -o D:/popcalc-offload/manual-drc-NEW.json hardware/popcalc.kicad_pcb
```

The closure/apply scripts are guarded historical migrations with recoverable before-copies. **Do not rerun their `--apply` commands after manual placement.** The handoff validator deliberately checks that movable parts are still staged and the board unrouted; it is not an acceptance test for a later routed board. Use normal KiCad update-from-schematic while preserving placement for subsequent approved circuit additions.

Changed canonical sources in this work: `hardware/popcalc.kicad_pcb`, `hardware/popcalc.kicad_sch` (architecture note only), `hardware/schematics/power.kicad_sch`, `debug.kicad_sch`, `exam.kicad_sch`, `hardware/libraries/symbols/popcalc.kicad_sym`, four new local lands, and both production BOM CSVs. Eight focused preparation/migration/validation tools were added under `hardware/tools/`. No firmware or Fusion source was changed, and no physical test, charging, fabrication or purchasing occurred.
