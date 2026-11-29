# Phase 27 electrical baseline and immediate closure gates

> **26 October2026 current:**199/199 drawn components have assigned, native-loadable footprints;canonicalPCB now contains all199,49fixed aligned keys and150staged movable parts.0schematic parity;ERC0/150 in both modes;6manufacturing DRC violations remain,470unconnected items. Nine package gaps closed;R60 reset-current limiter added. Charging stays disabled. Full display/camera/motor/side-power/pack-specific closure remains partial. Supersedes the Quilter workflow and older PCB/footprint counts. [Current handoff](manual-layout-handoff.md).


## Production power-annotation correction — 25 October 2026

Nine repeated nonphysical power references on the storage sheet now have unique identifiers, matching the corrected upload already accepted by Quilter. Exact recovery and verification evidence: `D:/popcalc-offload/phase27-power-annotations/`. All physical component metadata and all198components/169nets/537memberships preserved; PCB/BOMs unchanged. Native export annotation warning cleared. FreshdefaultERC0errors/150warnings; expanded0/155; canonicalDRC0geometric/341unconnected/81parity. Ninefootprint gaps and fabrication/interface gates remain unresolved; not manufacturing-ready.

Reproduce: `python hardware/tools/phase27_power_annotations.py`; `python hardware/tools/phase27_electrical_audit.py --power-annotations`; `python hardware/tools/phase27_parts_review.py --power-annotations`; `python hardware/tools/phase27_quilter_package.py --power-annotations`. Six package fault tests and three annotation tests pass. Do not repeat annotation `--apply`; historical checkpoint guards intentionally remain strict. No routing/Fusion/hardware changes.


## Three NOR series-resistor MPNs assigned — 25 October2026

Assigned **YageoRC0603FR-0733RL** to existingR404/R405/R406 in storage.kicad_sch and both203-row BOMs. Only hiddenMPN/Manufacturer/Datasheet and three corresponding BOM metadata fields changed; parsed sheet comparison preserves every other property, pin, value, position, UUID and footprint. Manufacturer verifies33Ω±1%,0603,0.1W at70°C,±100ppm/°C,max1.7×0.9×0.55mm. Power-limited voltage applies at33Ω;75V package limit is not an operating allowance. SI tuning/assembly/fault/pulse qualification remains open.

**Fresh executed:** ERC0errors/150warnings,expanded0/155; isolated flash/displayERC0/0 each.198refs/537memberships/169nets unchanged. CanonicalDRC0geometry/341unconnected/81parity;150footprints/4layers/1.6mm/0tracks-vias-boardzones unchanged.189assigned lands load with pin coverage;9unassigned remain. Procurement review159 explicitMPNs is not159qualifiedparts. Both BOMs retain203unique rows,198source refs+5external placeholders;C401/C402 remain the drawn flash circuit's two exact-passive gaps. JP1 remains open/unfitted,charging inhibited.

Evidence/recovery `D:/popcalc-offload/phase27-flash-series/`:before/,manufacturerPDF/inspectedPNG,part-plan,application-review,metadata-delta,bom-coverage,electrical-audit/logs. Reproduce `python hardware/tools/phase27_electrical_audit.py --flash-series`; `python hardware/tools/phase27_parts_review.py --flash-series`; `python hardware/tools/phase27_flash_series.py`. Do notrepeat--apply. Capacitor-budget/battery-TS accept--flash-series;12+8analytic tests pass. ActualcapacitorCLI remainsINCOMPLETE_EVIDENCE/exit2 andTSNOT_QUALIFIED/exit0, not power qualification.

R404/R405 carry processor-drivenCLK/MOSI;R406 carries flashDO→MISO. Quilter must not group all three nearU1 by default. No source-impedance/trace/timing proof yet validates33Ω. HistoricalQuilter reviews predate these three metadata assignments; connectivity unchanged, but their exact-source guards intentionally reject the newer storage fields until a new input version is prepared. Preserve historical snapshots rather than relabeling them current.

## Service-switch load findings — 25 October2026

**Follow-up:** actualV1.1 module drawing visually tracesR46=10k toP4GPIO35(BOOT), so nominalSW51 current is approximately0.66mA including carrierR9. C6GPIO9 has documented internal weak pull-up;45kΩ is typical, not a guaranteed switch-current bound. P4 requires1000µs reset-low;50µs is rail stabilization. Created an [isolated editable reset correction](../hardware/rev1/proposals/phase27-reset-contact/README.md),R9501=330Ω inSW50's discharge path. ActualERC0/0 and native pin/net assertions pass. Conditional3.6V study gives≤11.019mA initial current,0.117V finalEN and0.621ms to studythreshold before the additional1ms hold. Not production adopted or pulse/physical qualified. ExactC8/resistor/contact/module-state/timing/access checks remain.

Source-bound review found two reasons not to assign the existing keypad switch blindly toSW50–SW52. **SW50 shortsC8=1µF directly toGND**;R8=10k limits steady supply current but not the capacitor's initial discharge through the contacts. Stored energy is5.445µJ at nominal3.3V. This does not prove switch failure, but Panasonic's10µA2V..20mA15V **resistive** rating does not by itself qualify that pulse. **R10 is onC6_BOOT_EN, notC6_BOOT_N**, so it cannot be credited as an externalSW52 pull-up. Exact module boot-load details remain needed. SW51 has the source10k pull-up but still needs module/strap/service-access review.

`python hardware/tools/phase27_service_switch_review.py` binds23 current source hashes and records actual pin memberships plus explicitly hypothetical series-resistor/RC studies onD:/popcalc-offload/phase27-service-switches/. Five analytic discharge tests pass via `_test.py`. At the assumed3.6V/1% corner,180Ω permits20.202mA whereas200Ω permits18.182mA; neither is a production selection. Target0.25V is an analysis input, not a verifiedESP32-P4 enable threshold. C8 tolerance/ESR/moduleRC, contact bounce and pulse rating are unqualified. No resistor/switch added orfootprint assigned, no sourceERC/DRC rerun claimed. [Panasonic primary rating](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65). Next: verify module enable/boot circuits and whether a bounded series discharge path or a contact with documented suitable pulse rating is appropriate; preserve reset timing and power-off behaviour.

## Exact100nF bypass review prepared — 25 October2026

Prepared source-bound candidateYageoCC0603KRX7R7BB104 for existingC2/C7/C401. Actual current manufacturer sheet generated25October verifies100nF16V±10%X7R,maximum1.7×0.9×0.9mm. NativeKiCad measured the existing0603land; manufacturer-specific mounting guidance remains before production assignment. C6 isBAT_SENSE filtering, deliberately excluded pendingADC/settling review. [CandidateCSV,evidence and reproduction](../hardware/rev1/proposals/phase27-bypass-parts/README.md). No productionMPN/BOM/circuit/PCB change and no newERC/DRC claimed; flash-pullups remains the current source checkpoint. This does not close biased-capacitance or bulk-regulator gates.

## Current NOR pull-up assignments — 25 October 2026

R401–R403 now specifyYageoRC0603FR-0710KL;R407 specifiesRC0603FR-0747KL. These are routine exact-MPN selections for existing10k/47k0603 pull-ups. Hidden schematic metadata and four rows in each BOM changed; every value, connection, footprint, position and PCB byte is preserved. The [10k](https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL) and [47k](https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0747KL) manufacturer sheets specify1%,0.1W at70°C and maximum body1.7×0.9×0.55mm. Circuit voltage domains/reset/partial-power behaviour and assembly remain unqualified.

Fresh defaultERC0/150,expanded0/155,isolated reviews0/0 each;DRC0geometry/341unconnected/81parity.198references/537memberships/169nets unchanged. Both BOMs remain203rows, covering198source refs plus five external placeholders; all earlier193rows are byte-preserved. Five flash passivesC401/C402/R404–R406 remain exact-MPN gaps. Nine global footprint gaps remain. Procurement review156 explicitMPN fields is not a qualification count.

Current commands: `python hardware/tools/phase27_electrical_audit.py --flash-pullups`; `python hardware/tools/phase27_parts_review.py --flash-pullups`; `python hardware/tools/phase27_flash_pullups.py`. Evidence/recovery: `D:/popcalc-offload/phase27-flash-pullups/`. One-shot apply already ran; don't repeat. Older BOM/discharge checkpoint verifiers retain their strict historical expectations. The current wrapper verifies full metadata delta and live BOM coverage. Capacitor and battery-TS source-bound tools also accept--flash-pullups; actual capacitor result remains INCOMPLETE_EVIDENCE/exit2, TS remains NOT_QUALIFIED. No charging enable, layout, Fusion or firmware modification.

## Production BOM coverage correction — 25 October 2026

Both production BOMs omittedC401,C402,R401–R407,U401 despite their presence in the current production netlist. These ten rows are restored from current source; each BOM now203rows includes198 schematic refs and five retained external placeholders. All existing193rows remain a byte-identical prefix. The already-drawn U401 exact device value is recorded; nine passiveMPNs remain unselected. Review-only Murata/Yageo candidates are not production selections. All current source quantities/descriptions/footprints are checked, with the exact approvedJ1 descriptive-label exception. This is reference reconciliation, not qualification or authorization to order.

Reproduce: `python hardware/tools/phase27_bom_reconcile_test.py` and `python hardware/tools/phase27_bom_reconcile.py`. Six analytical/data-integrity methods and independent live coverage/delta checks passed. Missing/extra/duplicate/malformed/value/footprint/quantity and unapproved-MPN faults are rejected. Recovery, source bindings and reports: `D:/popcalc-offload/phase27-bom-reconcile/`. No schematic/PCB/Fusion/firmware change or fresh ERC/DRC execution. The electrical source remains the discharge-parts checkpoint; its older full-BOM delta checker rejects the appended rows by design, so use the reconciliation verifier for current BOMs. Procurement review198rows and production BOM203rows have different scopes. Current release package is historical.

## Current effective-capacitance gate — 25 October 2026

Added an executable check of the **actual source-bound regulator bank**, not new nominal capacitor assignments. It verifies C9/C10/C11 on SYS_RAW and C13–C17 on REG_3V3 against the current protected netlist. Current30µF input/98µF output labels give **INCOMPLETE_EVIDENCE (exit2)** because effective minimum/maximum bounds have not been established. A typical characteristic curve is not accepted as a guaranteed minimum. Murata's public characteristic-data route returned403; reference parts remain references and no production schematic/BOM/PCB changed in this increment.

[Power qualification](../hardware/docs/power-qualification.md) records the duty/LC interpretation and unresolved conditions. The1.8µH planning bound gives18µF effective output minimum; without C17 credit, four bulk parts need4.5µF each if equal. Missing upper bounds also prevent a numerical pass. The current1S duty screen does not invoke the separate extended low-duty condition. The2.5V screen point is the converter operating-floor comparison, not an actual lower bound for the calculator's regulated rail. Neither a passing numerical budget nor a larger nominal label establishes control-loop stability.

```powershell
python hardware/tools/phase27_capacitor_budget_test.py
python hardware/tools/phase27_capacitor_budget.py
# Expected current-data exit2: incomplete effective-capacitance evidence.
# After obtaining explicit bounds/provenance/conditions:
python hardware/tools/phase27_capacitor_budget.py --evidence PATH_TO_REVIEWED_BOUNDS_JSON
```

Twelve analytical tests pass. Two end-to-end CLI checks use clearly labelled **SIMULATED_BOUND** inputs:20µF credited output passes the numerical screen, while17.6µF fails; both retain physical-test/manufacturing-release flags false. Input shortfall, excessive output maximum, unsupported duty/inductance, typical-only data and invalid values/provenance are also tested. Output, blank bounds template, synthetic cases and source-page renders stay on `D:/popcalc-offload/phase27-capacitor-review/`. No synthetic case is current-device evidence. Existing actual electrical counts remain ERC0/150 expanded0/155; DRC0geometry/341unconnected/81parity, **not rerun** because production sources are unchanged. The current discharge-parts delta guard and protected hashes remain the applicable production checkpoint. Firmware and native Fusion are unchanged. DESIGN IN PROGRESS.

## Current discharge-resistor selection — 25 October 2026

R43–R45 now specify **Vishay CRCW0603100RFKEAHP**, retaining their existing100Ω values and0603 footprints. This is routine passive selection, not a circuit/rail/layout change. The [manufacturer family sheet](https://www.vishay.com/docs/20043/crcwhpe3.pdf) and its ordering table support the part; the exact MPN is also listed in Vishay's PCN-DBR-00001-2025-REV-0. The rated0.33W at70°C is conditional on assembled thermal performance. Maximum body is1.7×0.95×0.55mm. Original manufacturer rating/dimension pages were visually inspected; distributor0.1W shorthand was not used as the specification. No stock/price commitment or order was made.

The analytical screen deliberately uses zero internal sink resistance as the conservative passive-sink peak case, not TI's typical24Ω. Including1% initial tolerance and100ppm/°C drift to70°C gives external peak bounds0.11050W at3.3V,0.13151W at3.6V and0.30695W at5.5V, below the selected part's conditional P70 rating. These are rating screens, not proven system/fault rail maxima or assembled temperature measurements. No transient overshoot or negative sink-voltage model is included. Four analytical checks passed, including an injection case that **never reaches the target** and an unavailable-sink case with no guaranteed time. Capacitance scenarios1/10/47/100µF are illustrative, not selected camera/display load data. C6's nominal100nF at2.1V stores0.2205µJ; Q3's actual low-gate-voltage behaviour remains unverified.

**Land review remains explicit:** actual read-only PCB inspection confirms0.8×0.95mm pads,1.65mm pitch,0.85mm gap and2.45mm overall length. The suggested reflow land is0.75×1.00mm,0.75mm gap/2.25mm overall. The retained stock land is therefore not the manufacturer's exact recommendation; centering, soldering and thermal performance need designer/assembler review. No footprint geometry or assignment was changed to hide the difference. The unrouted board does not establish heat dissipation.

Current actual checks: **ERC0errors/150warnings; expanded0/155; PCB DRC0geometry/341unconnected/81parity**. Three added parity entries relative to78 are exactly missingMPN fields for R43–R45; no prior entry disappeared.198references/537memberships/169nets remain identical,189 assigned lands load with native pin coverage and nine footprints remain unassigned. The procurement review has152 explicitMPNs, not152 qualified components. R11's draft indicator resistor is now the only resistor BOM row with no exact MPN. Charging remains inhibited as drawn, JP1 open/unfitted.

```powershell
python hardware/tools/phase27_electrical_audit.py --discharge-parts
python hardware/tools/phase27_parts_review.py --discharge-parts
python hardware/tools/phase27_discharge_parts.py
python hardware/tools/phase27_discharge_screen.py --current
```

Evidence and recoverable pre-change camera/display/power sheets and both BOMs are on `D:/popcalc-offload/phase27-discharge-parts/`, including source PDFs/hashes, rating/RC scenarios, actual PCB-pad inspection, exact metadata proof, parity delta and full KiCad logs. The exact-MPN manufacturer PCN was readable through the web tool; both attempted direct archival mirrors returned403, recorded without claiming a local PCN PDF. The main specification PDF is archived. An initial UTF-8 parsing failure occurred before edits and was corrected explicitly. The bounded three-part wrapper reuses the existing metadata engine; the default23-part guard retains its original behaviour. Old checkpoint commands intentionally reject subsequent source changes; current mode uses separate evidence. Do not rerun the one-shot `--apply` or overwrite recovery.

No guaranteed system discharge delay, reverse-current isolation, safe-off IO level, rail-collapse sequencing, physical/thermal qualification or manufacturing release follows from this selection. No geometry, electrical connection, PCB, charging permission, Fusion model or firmware changed. **DESIGN IN PROGRESS.**

## Current static-resistor batch — 25 October 2026

Completed exact manufacturer metadata for **23 existing static resistors**, across power, USB, debug, camera and display sheets, and their rows in both BOMs. Nominal values, footprints, symbol/pin UUIDs, coordinates, all537 electrical memberships and PCB bytes are unchanged. This uses the Phase27 authorization for routine passives with established requirements; it does not approve a new power, camera, display or USB architecture.

| References | Unchanged resistance | Exact Yageo part |
| --- | --- | --- |
| R1 | 3.09kΩ | RC0603FR-073K09L |
| R2 | 1.78kΩ | RC0603FR-071K78L |
| R3–R5,R8–R10,R32 | 10kΩ | RC0603FR-0710KL |
| R6,R7 | 5.1kΩ | RC0603FR-075K1L |
| R30 | 470kΩ | RC0603FR-07470KL |
| R31 | 150kΩ | RC0603FR-07150KL |
| R33 | 1MΩ | RC0603FR-071ML |
| R34 | 300kΩ | RC0603FR-07300KL |
| R35–R37,R39–R42 | 100kΩ | RC0603FR-07100KL |
| R38 | 68.1kΩ | RC0603FR-0768K1L |

All ten exact [manufacturer sheets](https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL) were downloaded individually, checked for their own MPN/resistance/package/tolerance/rating/dimensions and archived with hashes. They specify1%,0603/1608,0.1W at70°C,75V maximum working limit,±100ppm/°C and maximum body1.7×0.9×0.55mm. Working voltage is also limited by resistor power. A separate deliberately conservative screen uses5.5V across each resistor,1% initial tolerance plus100ppm/°C drift from25 to70°C; worst dissipation is17.2444mW onR2. It is **not** a validated system/fault voltage, full-temperature derating, pulse/ESD or mounted-height assessment. Existing regulator/charger worst-case, TS, battery and GPIO-domain gates remain open; R1/R2 assignment does not enable charging.

R11 remains a draft indicator value. R43/R44 QOD and R45 ADC-discharge pulse/energy requirements were excluded from this static batch. They are the four remaining resistor BOM rows with no exact part. No availability/price claim or order release was added.

**Actual fresh KiCad10.0.5:**198references,537memberships,169nets; default ERC0errors/150warnings; expanded0/155; isolated flash/display ERC0/0 each.189 assigned lands load with pin coverage; nine footprint gaps remain. PCB DRC0geometric violations,341unconnected items,**78parity findings**. The13 added entries relative to65 are exactly missingMPN fields on the13 affected resistors already present on the untouched PCB; no prior entry disappeared. No synchronization, rule suppression, footprint move, track, via or zone was performed. JP1 remains open/unfitted and the source-derived charge inhibit remains intact.

Current commands:

```powershell
python hardware/tools/phase27_electrical_audit.py --resistor-parts
python hardware/tools/phase27_parts_review.py --resistor-parts
python hardware/tools/phase27_resistor_parts.py
```

Bulk evidence, exact originals of five schematic sheets/two BOMs, protected post-pull-up baseline, plan/load screens, ten PDF/text/hash records, metadata verification, parity delta and198-row procurement review are on `D:/popcalc-offload/phase27-resistor-parts/`. The review now has149 explicitMPNs, not149 qualified parts. `phase27_resistor_specs.py` can recheck the archived manufacturer sheets. The one-shot `phase27_resistor_parts.py --apply` refuses to overwrite recovery and must not be repeated. Its first staging attempt rejected mixed pretty/one-line schematic formatting before writes; the whitespace-aware instance locator was fixed and the complete structural check then passed. Preserve old checkpoint evidence; old audit modes and delta verifiers intentionally reject these later metadata changes. Current native v12 and firmware are unchanged. **DESIGN IN PROGRESS.**

## Current keyboard pull-up part closure — 25 October 2026

R20–R26 now specify **Yageo RC0603FR-0747KL**, the exact47kΩ/1%/0603 part already used by R407. This is routine passive completion authorized by the Phase27 brief, not adoption of a new architecture. Only the seven symbols' MPN/manufacturer/datasheet fields and their exact-part/status fields in both BOMs changed. Nominal47k values, existing0603 footprints, every symbol/pin/UUID/coordinate, all537 pin memberships and PCB bytes are preserved. Source-complete BOM parts are not an order release.

The [exact manufacturer specification](https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-0747KL) confirms47kΩ±1%,0.1W at70°C,75V maximum working limit and1.6±0.1×0.8±0.1×0.45±0.1mm body. At a deliberately labelled3.6V screen, minimum resistance46.53kΩ gives77.37µA/0.27853mW per LOW column,0.54159mA for all seven. This is a resistor-load screen, not proof of the calculator rail limits, IO-domain compatibility, matrix timing, solder height or thermal/physical qualification. Stock/price was not refreshed and no purchase occurred.

Actual KiCad10.0.5 results: **ERC0errors/150warnings; expanded0/155; PCB DRC0 geometric violations,341 unconnected items,65 parity findings.** The added seven parity entries are exactly missing MPN fields for R20–R26 on the deliberately untouched PCB; none of the previous58 entries disappeared. Do not synchronize them automatically. There are198references/169nets,189 assigned footprints with native pin coverage and nine unassigned. The regenerated198-row procurement review has126 explicit MPN fields, up seven; that count is not a qualification count. All charging-inhibit checks pass as drawn, with JP1 open/unfitted.

Evidence/recoverable originals are on the SD card at `D:/popcalc-offload/phase27-key-pullups/`: manufacturer PDF/hash/load screen, exact three-file originals, protected baseline, metadata proof, parity delta, and full `electrical-audit/` logs/netlist/ERC/DRC/land/procurement reports. Only the old *checkpoint's* audit commands below reject the new legitimate metadata; preserve those historical baselines rather than overwriting them. Current commands are:

```powershell
python hardware/tools/phase27_electrical_audit.py --key-pullups
python hardware/tools/phase27_parts_review.py --key-pullups
python hardware/tools/phase27_key_pullups.py
```

The separate one-shot `--apply` operation refuses to overwrite recovery files; do not rerun it. All23 production files are protected against changes during the read-only audit. Relative to the post-J1 baseline, only `keypad.kicad_sch` changed, and complete native S-expression restoration proves the change is limited to the named metadata. Both BOMs preserve all other rows/fields. The four-layer PCB remains byte-identical,150 footprints, no tracks/vias/zones,1.6mm nominal. No Fusion, firmware, power-up or physical validation occurred in this increment. The tracker also corrects stale pre-integration flash and historical motor recommendations, without adopting a new part or revising any architecture.

## Approved J1 increment — 25 October 2026

The owner approved **GCT USB4105-GF-A for J1 only**. The exact part and reviewed footprint are assigned in the production USB schematic and both BOM records. All 537 pin/net memberships and all 17 J1 terminals are unchanged. Default ERC is **0/150**, expanded **0/155**; PCB DRC remains **0 geometric violations / 341 unconnected items / 58 parity findings**. Nine footprints remain unassigned. PCB bytes, placement, routing, layers and outline are unchanged; charging remains inhibited as drawn.

Current evidence is `hardware/validation/phase27-j1-approved/`. Use `python hardware/tools/phase27_electrical_audit.py --approved-j1`, `python hardware/tools/phase27_parts_review.py --approved-j1` and `python hardware/tools/phase27_verify_j1.py`. Historical `--current` and default snapshots deliberately reject this source change; do not overwrite them. [Connector integration report](phase27-j1-integration.md) records recovery copies, exact delta, checks and remaining physical/whole-port gates.

## Historical checkpoint — 24 October 2026

The existing flash integration commit `bf1976f` supersedes the earlier188-reference baseline below. A fresh read-only check against its captured netlist reports **198 references,537 pin memberships,169 nets**; ERC **0 errors/150 warnings**, expanded **0/156**. The unchanged four-layer board reports **0 geometric DRC violations,341 unconnected items and58 parity findings**. **48** production references are absent from the board; ten schematic footprints remain unassigned. Existing charging inhibition is unchanged. These results do not establish electrical or manufacturing readiness.

Current evidence and the regenerated198-row parts review are under `hardware/validation/phase27-current/` (archive reference `../hardware/validation/phase27-current/audit.json`). Reproduce with `python hardware/tools/phase27_electrical_audit.py --current` and `python hardware/tools/phase27_parts_review.py --current`. The default mode deliberately rejects production changes against the historical baseline; do not overwrite that baseline to force a pass. Current mode requires exact connectivity equivalence to the recorded post-flash netlist and checks all protected-source hashes before/after.

J1 remains unassigned in production. The GCT proposal and existing Fusion USB reservation/opening are distinct from a production PCB placement or a real plug-fit test. Display, camera, motor/end-sensing, power-button and finished battery qualifications remain open. The old47 parity and38 absent-reference counts below are historical.

### Display logic-rail correction

The existing integration netplan's optional backlight feed from the300 mA3.1 V LDO was rejected: its nominal study point requires301.57 mA even with ideal conversion, before losses or logic load. The revised plan also makes stability capacitance mandatory, distinguishes floating-enable OFF from normal operation, removes an erroneous reset-reserve ground entry and avoids copying review power flags onto regulator-driven outputs.

An [isolated native logic-rail circuit](../hardware/rev1/proposals/phase27-display-logic/README.md) now includes a project-local UDFN4 symbol, EN tied to its own proposed switched input, and explicit local capacitors. Actual ERC0/0, five IC terminal/net assertions and numbered manufacturer-land checks passed. Capacitor MPNs/lands intentionally remain unselected. The candidate is not adopted: panel current, rail/headroom, reset and sequence qualification remain open. See its source evidence and corrected netplan (archive reference `../hardware/validation/phase27-integration/display-stepper-netplan.md`). All23 production hashes and the PCB were preserved; no new production ERC result or physical test is implied.

## Historical pre-flash baseline

23 October 2026. **DESIGN IN PROGRESS.** This is a focused electrical evidence note for the Phase 27 master plan, not a second completion tracker. No production schematic, PCB, rule, part selection, GPIO connection or charging control was changed.

Fresh checks are reproducible from the repository:

```powershell
python hardware/tools/phase27_electrical_audit.py
```

Machine results (archive reference `../hardware/validation/phase27-electrical/audit.json`), exact commands (archive reference `../hardware/validation/phase27-electrical/commands.json`), GPIO allocation (archive reference `../hardware/validation/phase27-electrical/gpio-allocation.csv`), [native land coverage](../hardware/rev1/footprint-pad-audit.csv), [live pin nets](../hardware/rev1/connectivity.json) and board footprint snapshot (archive reference `../hardware/validation/phase27-electrical/board-footprints.csv`) are generated by the read-only tool. Expanded ERC changes only a separate diagnostic project copy; production rule configuration is hashed and preserved.

| Current source check | Result |
|---|---|
| Production netlist | 188 component references, 510 pin memberships, 164 nets; identical to Phase 23D |
| Default ERC | 0 errors / 150 warnings, all `isolated_pin_label` |
| Expanded ERC | 0 errors / 156 warnings: same 150 plus six footprint-filter findings |
| Isolated flash / display review ERC | Each 0 errors / 0 warnings |
| Footprint loading | 178 assigned lands load with symbol-pin coverage; ten unassigned |
| PCB configuration | Four copper layers, nominal 1.6 mm; 150 footprint instances; zero tracks, vias or zones |
| PCB DRC with schematic parity | 0 geometric/manufacturing violations; 341 unconnected items; 47 parity findings = 38 missing footprints + nine stale pad-net assignments |
| Physical verification | None; neither a passing ERC nor native land loading qualifies the circuit |

The isolated-label warnings include camera/DSI boundaries. They have not been suppressed or dismissed as evidence of completion. All 150 PCB reference identities exist in the current schematic; 38 schematic references are absent from the PCB (including U2/U4 and the ten unassigned parts). The nine stale PCB pad nets are U1.27/28's old touch names, U1.67â€“72's old SD names and U1.81's old EXP_GPIO name. They intentionally remain untouched for designer-controlled synchronization. Clearance findings, unrouted connections and parity are separate lists. In particular, a clean geometric report cannot validate unplaced U4's land against the 0.20 mm global clearance rule.

All 23 protected production source/library files remain byte-identical. PCB SHA-256 before and after is `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. No automatic schematic-to-PCB synchronization occurred.

## What can be approved, and what evidence is still missing

**External flash — current production status:** the existing ten-part W25Q512JVEIM integration from commit `bf1976f` is present in the production schematic: U401,R401–R407,C401–C402. U1 pads27/28/61/81 are assigned to FLASH_CLK/FLASH_MOSI/FLASH_MISO/FLASH_CS_N: GPIO12/13/34/53. The earlier [ten-part review and pin map](../hardware/rev1/proposals/phase23b/README.md) remain traceable design evidence; they must not be confused with a physically tested storage device. Reviewed module schematics tie their LP/IO4/IO6 supplies to ESP_3V3; GPIO39â€“48 are a different VO4-fed domain. The [current Waveshare pin table](https://docs.waveshare.net/ESP32-P4-Module/) corroborates pad identity and separately lists 16 MB and 32 MB boot-flash SKUs. Record the purchased module marking before asserting which variant is present.

The exact W25Q512JVEIM review (archive reference `../hardware/docs/phase23c-flash-electrical.md`) and [standalone bring-up app](../firmware/diagnostics/flash23d/README.md) remain the implementation path. GPIO34 selects JTAG source only when its eFuse policy enables the strap. A 47 kÎ© pull-up defines a released input; it cannot defeat flash DO driving LOW. Similarly, 10 kÎ© on CS cannot defeat an actively LOW or held GPIO53. Neither pull-up nor 33 Î© series resistors provide powered-off isolation.

The recorded integration identifies the M device/land/passives and four GPIOs; it does not establish physical power/reset behaviour. The existing shared-rail contract is common regulated power, no independently powered endpoint/programmer, no CS hold LOW across sleep/reset, and controlled sleep/shutdown after BUSY clears. This does **not** claim partial-power or hung-CPU fail-closed safety. If those are required, approve a separately reviewed isolation/reset architecture first. Physical module/JTAG identification, CS/strap/reset/sleep rail traces and full-range fixture results remain open. The existing diagnostic protects scratch sectors and does not silently format files. The local IDF Winbond/generic sources retain the density and dedicated four-byte-command path; that is source eligibility, not a 64 MiB hardware test.

**HOTHMI display:** use the existing [native editable connector/boost review](../hardware/rev1/proposals/phase23d/README.md), not a newly invented circuit. Manufacturer [product information](https://www.hothmi.com/product/3-5-inch-sunlight-readable-tft-mipi-st7701s/) still identifies the exact non-touch lead and ST7701S. The archived family PDF, `hardware/datasheets/hothmi-st7701s.pdf` (SHA-256 `36dc72bba3bc11280e9253a3383940a7a810640202af85eb61f84d1b36d19b5a`), is the dimension/contact/timing authority; its web download was unavailable to the browsing tool on this pass. Existing qualification evidence (archive reference `../hardware/docs/display-qualification.md`) is retained.

The 20 contacts are accounted for in the review, including two data lanes and the clock pair. Production still lacks an approved final mating connector, panel rails and backlight stage. Before integration obtain: exact V3-0 tail face and thickness acceptance for FH12-20S-0.5SH(55); non-touch contacts 1â€“5 disposition; VCI/IOVCC operating-current, inrush and sequence limits; reset/off-state levels; and backlight maximum-current/dimming limits. VCI's provisional 3.0â€“3.3 V window excludes unchecked direct use of the existing 3.3067 V nominal converter. A nominal 3.0 V LDO also cannot guarantee a 3.0 V minimum under negative tolerance/dropout. Do not choose a regulator before closing this contradiction/current budget.

The [TI TPS61165 datasheet](https://www.ti.com/lit/ds/symlink/tps61165.pdf) supports the review's boost topology, 200 mV feedback and DBV pin mapping. Its 3 V minimum input excludes unqualified use down to a 2.85 V system rail. The 2.61 Î© study gives 76.63 mA nominal / 74.35â€“78.95 mA calculated from reference/resistor tolerances. Panel 80 mA is a typical value, not a documented maximum; this calculation is not LED qualification. Exact inductor, diode and capacitor selections remain pending, including open-LED voltage and thermal limits. CTRL LOW stops switching but does not isolate the boost diode path. No new backlight/panel power IC was approved here.

**Selected camera:** [Seeed SKU 114992267](https://www.seeedstudio.com/IMX219-77-Camera-77-FOV-Applicable-for-Raspberry-Pi-V2-Camera-p-4605.html) remains listed as an IMX219-77 replacement assembly, US$9.90 and in stock on this check; delivered cost is unquoted. Its public listing does not close the raw-head numbered connector, mating orientation, complete mechanical envelope/mass, rail currents/sequence or moving-flex specification. Do not infer those from a product photo or a different IMX219 board.

The [official Pi Camera V2.1 schematic](https://datasheets.raspberrypi.com/camera/camera-v2-schematics.pdf) documents a useful separate reference: DF37NC-30DS-0.4V head connector, 1.2/1.8/2.8 V support, a 24 MHz oscillator and host-control level handling. These are not verified Seeed contact assignments. The current [Espressif sensor component 2.6.0](https://components.espressif.com/components/espressif/esp_cam_sensor/versions/2.6.0/readme) still omits IMX219; P4 CSI capability does not supply its driver. A complete documented Pi V2 is an R&D comparison requiring approval and a driver/packaging plan, not an autonomous camera substitution. Request Seeed's head drawing, numbered pinout and sequencing first; then design the stationary carrier/flex support. The cost of carrier, dynamic flex, connectors and driver work is additional to the head price.

**Motor, end stops and side control:** camera GPIO51 currently exposes one `CAM_POSITION_N` input. It is not two end stops, an obstruction measurement or a selected motor driver. Motor type/current/force and hardware current-limiting/feedback must precede final GPIO allocation. The Phase 26C mechanical side button is already modelled; its electrical function is separate. SW53 still grounds TPS63070 REG_EN while closed. A momentary switch in parallel would remove power while held and restart on release; it is not a latched smartphone power/wake circuit. GPIO48 is only a proposal and remains NC; its VO4 domain cannot be presumed 3.3 V or a true powered-off wake source. GPIO6/54 and crystal pins must not be allocated merely because the carrier marks them NC.

## Historical ten-gap snapshot — J1 subsequently assigned; nine remain

The actual missing assignments are `J1â€“J4`, `JP1`, `SW50â€“SW53`, `D50`. They remain part-selection/mating/function decisions, not broken library loading. The existing [exact candidates](../hardware/rev1/proposals/phase22/footprint-candidates.csv) and [pin-derived requirements](../hardware/rev1/proposals/phase20/unassigned-part-requirements.csv) are preserved. No candidate has silently become an approved component.

- J1: GCT USB4105-GF-A candidate; approve retention suffix, actual mating access and whole-port protection/current policy.
- J2: select after the actual three-wire protected pack and polarity are known. A generic JST housing cannot establish harness polarity or NTC identity.
- J3/J4: approve low-profile bench/service connector and safe adapter/power-off behavior. J3 is regulated 3.3 V only; J4 has no power pin.
- JP1: remain physically open/unpopulated. The older tall Harwin service-header candidate is not a fit approval.
- SW50â€“52: existing Panasonic service-switch candidates need access/height and low-level-contact review.
- SW53: approve maintained-OFF versus requested momentary UI/wake architecture; they serve different functions.
- D50: approve colour, polarity and indication requirements. It is an exam-request indicator, not proof of exam isolation.

TPS63070 RNM0015A remains the manufacturer-derived 15-terminal land. Its 0.15 mm copper gaps require fabricator/assembler acceptance and a narrowly scoped approved rule; four layers do not resolve this. No exception or global relaxation was implemented. Power analysis (archive reference `../hardware/docs/phase19b-power-verification.md`) and later tracker corrections remain relevant; successful empty-board DRC is insufficient for this unplaced part.

## Battery procurement and safe first power

`605090` is still a format proposal, not a manufacturer-approved finished-pack MPN. A narrow search did not establish an exact protected PCM+NTC pack with a controlled maximum drawing that fits. Manufacturer [ZERNE's sizing guidance](https://www.zerne-battery.com/How-to-Read-LiPo-Battery-Model-Numbers-and-Size-Codes-id07051945.html) distinguishes nominal cell codes from completed protected/harnessed dimensions. No existing component was replaced.

Use the Phase 27 Fusion team's actual budget for an RFQ: rear inner surface Z13.2 minus nominal PCB rear allocation Z6.6 gives 6.6 mm gross. Illustrative 0.2 mm separation on each side gives **6.2 mm maximum finished-pack thickness before any additional supplier-required life expansion, insulation, mount or tolerance allowance**. These illustrative clearances are not validated battery limits. The 6.5 mm study still conflicts by 0.3 mm / 1350 mmÂ³ in the native model; no compression, wall thinning or external-size change is authorised by this calculation.

Request one controlled finished-pack drawing/MPN with maximum X/Y/Z at specified state of charge, PCM/insulation/wire/NTC protrusions, service-life expansion, 4.2 V charge policy, guaranteed charge/discharge/pulse limits, PCM thresholds, exact NTC R/T curve and tolerances, three-wire connector/polarity, transport/test evidence, quantity-one availability and delivered price. Keep the 605090 preference; any differently sized substitute needs approval and Fusion fit verification. No price or safety claim can responsibly be attached to an unselected generic pack.

**24 October focused follow-up:** one exact thinner alternative is documented for owner comparison, not substituted: VARTA56427201022, manufacturer Rev1-0426, maximum finished60.50Ã—37.50Ã—5.40mm including label, PCM and a three-wire10kÎ©/B3380K NTC harness. Its 2 A continuous limit does **not** cover the existing2.32â€“2.61A low-voltage peak sensitivity. The 1400 mAh capacity, native retention/harness fit, expansion and TS/pulse-current limits need approval. Observed single-unit retail availability and the current manufacturer datasheet are recorded in the narrow proposal and hashed evidence (archive reference `../hardware/validation/phase27-continuation/battery/README.md`). Generic 605090 selection and disabled charging remain unchanged.

The fresh netlist proves U2 active-low CE pin 4 shares R3.2 and JP1.1; R3.1 shares U2 OUT, while JP1.2 remains GND on a separate net. Thus charging stays hardware-disabled **as drawn with JP1 open/unfitted**, not tamper-proof or physically qualified. R3 is 10 kÎ© and no GPIO drives CE. Closing JP1 enables charging; do not fit a shunt. First bench-power work must retain that state and use the documented regulated 3.3 V input/source-selector isolation, with the battery absent and no simultaneous regulator/bench selection. Actual pack/NTC/current/thermal qualification is a separate mandatory procedure.

## Immediate order of work

1. Obtain exact display tail/rail/LED data and selected camera-head pinout/drawing. These unlock real circuits; repeating ERC cannot.
2. Approve flash power/reset contract and exact circuit after identified-module reset evidence; use the existing fixture app rather than inventing isolation.
3. Approve motor/driver/end-stop architecture and side-control power behavior with the available GPIO-domain budget.
4. Approve documented finished battery and remaining connector/service parts; retain charge inhibit.
5. Integrate each approved circuit, repeat net-delta/ERC/native land audits, then let the designer perform PCB synchronization, essential placement and routing. The 44 key-coordinate mismatches and unqualified fabrication stack remain independent release blockers.

No supplier message, purchase, power-up, flashing, eFuse write or physical test was performed. Firmware builds from earlier phases are historical evidence unless separately rerun by the Phase 27 firmware workstream.
