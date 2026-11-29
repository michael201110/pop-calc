# Phase 27 — authoritative prototype completion plan and handover

This dated engineering record retains the original evidence names. The [current hardware index](../hardware/README.md) links to the current release.

> **26 October2026 current:**199/199 drawn components have assigned, native-loadable footprints;canonicalPCB now contains all199,49fixed aligned keys and150staged movable parts.0schematic parity;ERC0/150 in both modes;6manufacturing DRC violations remain,470unconnected items. Nine package gaps closed;R60 reset-current limiter added. Charging stays disabled. Full display/camera/motor/side-power/pack-specific closure remains partial. Supersedes the Quilter workflow and older PCB/footprint counts. [Current handoff](manual-layout-handoff.md).


> **Current PCB checkpoint — 26 October 2026, 07:36 UTC:** Review job `6adefd3f396c681c4a28f6fa` remains at **7/9 steps, no candidates**. The submitted job details confirm single-sided layouts, 0.6 mm component clearance, F.Cu Signal / In1.Cu Ground / In2.Cu Power / B.Cu Signal, 90 Ω USB, one switching-converter group and 22 bypass assignments. Against the uploaded custom 1.60 mm stack model, Quilter calculates a 0.291 mm USB track and 0.21 mm pair gap (90.041 Ω). This is not fabricator-qualified. Preserve the confirmed 0.20 mm trace-clearance minimum. The 189-reference F.Cu region has not yet been verified against exported output. Current evidence (archive reference `phase27-quilter-review.md`), [handoff](AI_HANDOFF.md).

> **Historical PCB checkpoint — 26 October 2026, 07:06 UTC (run subsequently failed; see above):** The approved duplicate-file replacement succeeded and the new hard-backside-footprint-keepout Quilter review job `6adef47d9bdb69e30cf78eb5` is running, initially 0/1/no results. All 12 input files parsed; native source audit confirms 188 SMT on F.Cu, exact 49-key/net/outline/four-layer preservation, and no routing or copper zones. Saved constraints retain the 0.20 mm width/clearance floor and all reviewed electrical groupings. An exported output must still prove the keepout was honored. Earlier candidate DRC counts are superseded by refreshed-zone checks: Candidate 5.1 has 22 violations/2 unconnected and Candidate 4.1 21–22/2; both still fail one-sided SMT and USB clearance/short checks. Production PCB is unchanged. See Quilter evidence (archive reference `phase27-quilter-review.md`) and [current agent handoff](AI_HANDOFF.md).

> **Mechanical blocker refinement — 26 October 2026, 06:01 UTC:** The current Fusion v12 model no longer shows the historical F1/camera clash: the exact native audit reports zero solid interferences at rest, and the 49-pose 0–12 mm motion sweep reports zero exact-solid interferences. The measured nominal F1-to-support-frame gap is 0.30 mm. This clears the modeled clash only; the motor is still a generic unselected envelope, so actual motor, tolerance and physical movement remain open. The 6.5 mm battery study still overlaps the rear shell by 0.3 mm. See [mechanical evidence](phase27-mechanical.md).

> **Current placement/routing checkpoint — 26 October 2026, 05:57 UTC:** The authenticated Quilter job `6adee4d3392facf666ab1fe4` is live at 7/9 with no candidate yet (last poll at about 05:56 UTC); do not restart it. The owner’s screenshot confirms the required minimum trace clearance of 0.20 mm. KiCad 10.0.5’s native one-sided input check reports 189 footprints, 188 SMT on F.Cu, none on B.Cu, four copper layers and no routing/vias/copper fills. Crucially, the exact uploaded input was independently checked against current Fusion and firmware key geometry and aligns **49/49** switches, openings and guides at 11.5 mm scientific-row / 13 mm numeric-row pitch (max centre error <3e-14 mm). The earlier report of 44 mismatches is still true of the unchanged production PCB, not the active Quilter input. Single-sided SMT is still a Quilter preference until verified on output; candidate DRC and placement remain pending. Review report: Quilter (archive reference `phase27-quilter-review.md`); native alignment result: `archived evidence/phase27-quilter-review/mechanically-aligned-key-input-20261026/source-alignment-check/keyboard-alignment.json`. Production PCB SHA-256 is unchanged.

> **Updated PCB/Quilter checkpoint — 26 October 2026, 05:16 UTC:** The owner’s current Quilter screenshot confirms a hard **0.20 mm minimum trace clearance**. Fresh KiCad 10.0.5 export and comparison confirms the prepared D-drive placement package matches current source metadata/connectivity (198 components, 169 nets, 537 pin memberships), with 189 assigned footprints and nine unassigned (D50, J2–J4, JP1, SW50–SW53). Its native PCB comparison passes for the 49 fixed key switches, unchanged J1 review position, outline and four layers; all 50 retained SMT footprints are on F.Cu, with zero tracks/vias/copper pours. The archive contains current child sheets and project; the root differs only in flattened Sheetfile paths. Evidence: `archived evidence/phase27-quilter-placement-input-audit-20261026/current-source-package-audit.json`. The duplicate Quilter draft still shows the explicit “Replace files?” confirmation; the package has not been uploaded. J1 remains at its existing, off-centre review coordinate; no position is approved by this check. Production PCB hash remains unchanged. The older routed job status was not newly polled this turn. See Quilter review (archive reference `phase27-quilter-review.md`) and [agent handoff](AI_HANDOFF.md).

> **Current PCB checkpoint — 26 October 2026, 04:23 UTC:** The live fixed-placement Quilter job `6adecbcc94230abd45388022` remains at router step 8/9, with 189 components already placed, 554 pins to route and no complete candidate; “Complete Board” is disabled. Its converter group U4/L1/C9/C16 has two distance checks outside a 10 mm target (15.3 and 16.3 mm); output pin distance passes at 2.5 mm. Of 49 placement-region entries flagged, the inspected `group_23` is explicitly `Not checked` because it is a `User Placed` D1/SW1 group, so these aggregate entries remain unverified rather than confirmed physical violations. The separate DRC card reports “All checks pass,” which does not clear the converter issue or complete routing. Hard minimum trace clearance remains 0.20 mm. An isolated one-face review input retaining all 49 keys and J1 while staging 139 other components is on `archived evidence/phase27-quilter-review/placement-enabled-key-usb-anchored-20261026/`; it has not been uploaded or run. Production `hardware/popcalc.kicad_pcb` remains unchanged. See the current Quilter audit (archive reference `phase27-quilter-review.md`) and [agent handoff](AI_HANDOFF.md).

> **Updated checkpoint — 26 October 2026, 05:08 UTC:** The saved Fusion v12 calculator passed a fresh 49-pose camera sweep from 0–12 mm at 0.25 mm steps: zero feature errors, zero exact-solid interferences, commanded head travel within 0.001 mm and at least 23.6018 mm conservative box clearance to the six guide keepers. Full pose data is on `archived evidence/phase27-v12-motion/batches/camera-motion-sweep-v12-complete.json`; the saved v12 reopened cleanly after every temporary test batch. For Quilter, a duplicate draft parsed the complete KiCad project and all ten schematic sheets but correctly warned it would only route the already placed components. A replacement placement-input ZIP retaining the 49 keys and J1 and unplacing the other 139 review footprints is ready on D:. Quilter's “Replace files?” confirmation is pending; the production PCB and running route job remain untouched.

## Candidate ground connection repaired

Separate routed derivative now has zero native unconnected items after the U2ground repair. Existing parts/routing and production PCB preserved. Remaining USB/clearance errors prevent adoption; exact results and artifact (archive reference `phase27-quilter-review.md`).

## Quilter results received — validation found remaining defects

Six99%-routed candidates generated. First downloaded and checked locally:all49keycentres preserved,actualrouting present. NativeDRC after refill finds21errors and1openU2ground connection; USBphysicschecks alsofail. No output adopted or fabrication release. Exact evidence and next repairs (archive reference `phase27-quilter-review.md`).

## Quilter computation started

The [full-layout job](https://app.quilter.ai/jobs/6addc287d631e06721f589d1) is running for189components/39to place/554pins to route. Candidate pending, not a fabrication release. Corrected source-derived circuit settings before submission; production PCB unchanged. Download and independently validate results when complete. Setup and evidence (archive reference `phase27-quilter-review.md`).

## Production power-annotation correction — 25 October 2026

Nine repeated nonphysical power references on the storage sheet now have unique identifiers, matching the corrected upload already accepted by Quilter. Exact recovery and verification evidence: `archived evidence/phase27-power-annotations/`. All physical component metadata and all198components/169nets/537memberships preserved; PCB/BOMs unchanged. Native export annotation warning cleared. FreshdefaultERC0errors/150warnings; expanded0/155; canonicalDRC0geometric/341unconnected/81parity. Ninefootprint gaps and fabrication/interface gates remain unresolved; not manufacturing-ready.

Reproduce: `python hardware/tools/phase27_power_annotations.py`; `python hardware/tools/phase27_electrical_audit.py --power-annotations`; `python hardware/tools/phase27_parts_review.py --power-annotations`; `python hardware/tools/phase27_quilter_package.py --power-annotations`. Six package fault tests and three annotation tests pass. Do not repeat annotation `--apply`; historical checkpoint guards intentionally remain strict. No routing/Fusion/hardware changes.


## Quilter annotation/import closure — 25 October 2026

Nine duplicate nonphysical power references corrected in an isolated upload; native export warning and actual Quilter ten-flash-part matching notice both cleared. Three regression tests and exact198component/169net/537membership equivalence pass. All12filesParsed; job-local layerroles now match approvedSignal/Ground/Power/Signal. No canonicalPCB/production schematic edits or routing submission. Fabrication/footprint/interface gates remain open. Evidence and reproducible commands (archive reference `phase27-quilter-review.md`).

## Upload-package regression gate — 25 October 2026

Added a reproducible full-metadata/netlist comparison and six passing fault tests for the flat Quilter package. Production files unchanged; remaining ten-flash-part importer matching notice and KiCad export annotation warning remain explicit. Evidence and commands (archive reference `phase27-quilter-review.md`).

## Quilter full-input upload — 25 October 2026

Latest flash-series review validated, matching project and all ten schematic sheets added; both missing-file warnings cleared. Actual corrected flat upload now shows all twelve files Parsed. Original missing-file warnings resolved; one importer notice remains for ten flash-part matches despite source-equivalent KiCad connectivity. Canonical PCB unchanged. See review evidence (archive reference `phase27-quilter-review.md`); parser acceptance and routing remain separate milestones.

## Production NOR series parts completed — 25 October2026

Three existing33R partsR404–R406 now have exactYageoMPNs in production source/bothBOMs, with a bounded metadata-only delta. FreshERC0/150,expanded0/155;canonicalDRC0geometry/341unconnected/81parity.198refs/537memberships unchanged;PCB untouched. C401/C402 remain flash-passiveMPNgaps. Currentcheckpoint **flash-series**; [reproducible commands](phase27-electrical.md). HistoricalQuilterreview sourceguards now intentionally reject the newer metadata and must be versioned before use. Fullgoal remains DESIGN IN PROGRESS; no SI/physical qualification orcharging enable.

## Service-contact qualification — 25 October2026

Now prepared actualnativeKiCad isolated330Ω reset-discharge proposal withERC0/0,verifiedpin/nets and inspectedSVG/PNG. Manufacturer module trace resolves extraP4BOOT10k andC6GPIO9internalpull; P4reset-low requirement is1ms. Conditional current/timing review retained without changingproduction. [Files,commands and remaininggates](../hardware/rev1/proposals/phase27-reset-contact/README.md).

Actual source review exposesSW50's direct1µF capacitor discharge and provesR10 is not onSW52'sC6_BOOT_N net. Reusing keypad switches cannot be declared electrically qualified from10k steady current alone. Source-bound pulse/RC study and five analytic tests added; no production circuit/footprint change. [Exact findings and next step](phase27-electrical.md). Fullgoalremains DESIGN IN PROGRESS.

## Bypass part preparation — 25 October2026

ExactYageo100nF16VX7R candidate forC2/C7/C401 is now source/PDF-bound and native-land measured. Maximumheight0.9mm, not an assumed resistor profile. Manufacturer mounting/assembler review remains before production assignment; C6'sADCfilter role is excluded. [Real candidateCSV and checker](../hardware/rev1/proposals/phase27-bypass-parts/README.md). No production/BOM/PCB/Fusion change; fullgoal remains DESIGN IN PROGRESS.

## Newer source-reconciled Quilter input — 25 October 2026

Native centred-port study now checks618 temporary-solid pairs against103 modeled bodies. Centring at unchangedY hits retention; centred+1.4mm outward clears battery/retention with0.35mm nominal retention gap but requires opening/edge/stake review. No saved model change. It also exposes current full-plug envelope collisions with shells/substrate; previous nose-only checks did not prove whole-port fit. [Results and limits](phase27-usb-connector.md). USB fixed placement remains open beforeQuilter layout.

Native edge screen checked22padinstances/6holes at all three positions: centred/outward retains0.300mm minimum copper-edge and0.500mm drill-edge margins. Only0.050mm copper headroom over currentrule; requires tolerance/process review and body-overhang/support approval. No canonical or review placement change.

CurrentFusionv12 read-only tightbounds and four nativeKiCad in-memory side/orientation trials derive a review-only J1 anchor124.800/183.155mm,B.Cu180° for the existing off-centre reservation. The owner questioned that position; it is not frozen or applied. Physicaledge localY3.675 differs from labelY3.1; exactshell/mating/stackup remains unqualified. Coordinate proposal and limits (archive reference `phase27-quilter-review.md`). Native217parameters/1706timeline remains unmodified.

Follow-up verified theJ1 hole-clearance finding against the cached manufacturer drawing and exact stock land: two physical regions reproduce0.194402718mm nominal rounded-land gap, below0.25mm. Seven analytic geometry tests pass. No footprint/rule change; fabricator review and any owner-approved local exception remain separate from approved connector selection. [Exact evidence](phase27-usb-connector.md).

Prepared a separate189-footprint review:39 missing source-assigned parts staged off-board for placement,10 stale U1 pad assignments corrected to current production source,517 source memberships/618 physical pads checked. Eight native mutation tests pass. ActualDRC6 errors/443unconnected exposes twoTPS63070 copper-clearance and fourJ1 mounting-hole-clearance conflicts; no rules relaxed. CanonicalPCB remains unchanged. Nine source footprint gaps plus incomplete display/camera/motor integration, fixed mechanical interfaces and fabrication constraints still prevent complete routing submission. Use Quilter for electronic placement/routing once this input is complete; no need to manually place every electronic part. Current artifact and reproducible checks (archive reference `phase27-quilter-review.md`). Full goal remains DESIGN IN PROGRESS.

## Current Quilter/review PCB milestone — 25 October 2026

Owner authorized Quilter assistance. Created the existing-account review project and a separateSD-card PCB with all49 switch centres aligned. Corrected the absolute-coordinate footprint-keepout translation defect exposed by its first DRC;20 regressions,196 native pad checks and corrected reviewDRC0violations/341unconnected pass. CanonicalPCB unchanged;48 missing refs/9 schematic footprint gaps and stackup/interface decisions still block complete routing submission. Upload is pending the Edge extension's file-URL setting; no routing job ran. Actual review files, URLs, commands and limits (archive reference `phase27-quilter-review.md`).

The isolated backlight-inductor native land now resolves the previous pad-dimension ambiguity, with a corrected4.0mm maximum-height reservation and explicit typical-current limitation. [Review library](../hardware/rev1/proposals/phase27-backlight-land/README.md). No new component adopted. Full Phase27 objective remains active/incomplete, DESIGN IN PROGRESS.

## Current NOR passive closure — 25 October 2026

Assigned exact verified Yageo parts to the four existing flash pull-upsR401–R403/R407 in the production schematic and both BOMs, preserving values/nets/footprints/PCB data. Fresh KiCadERC0/150,expanded0/155;DRC0geometry/341unconnected/81parity. Full metadata delta and203-row BOM/source coverage pass. [Current evidence and reproduction](phase27-electrical.md). Five flash passives remain without exactMPNs; voltage/reset/strap and physical qualification are still open. Battery/display/camera/motor and owner layout remain blockers. No physical validation, charging enable or release claim. Full Phase27 goal active/incomplete; DESIGN IN PROGRESS.

## Current production BOM repair — 25 October 2026

Restored ten omitted rows for the already-drawn photo-flash circuit in both production BOMs. Each now has203rows: all198 schematic references and five preserved external placeholders. The previous193rows remain byte-for-byte unchanged; nine flash passives retain unresolved exactMPNs. No isolated-proposal component was silently adopted. Six regression methods and live source/coverage/delta checks pass. Reproduce with `python hardware/tools/phase27_bom_reconcile_test.py` and `python hardware/tools/phase27_bom_reconcile.py`. Recovery and full evidence stay onD:. PCB/schematic/native/FW sources unchanged. This fixes procurement coverage, not component or fabrication qualification. Full Phase27 objective remains active/incomplete; DESIGN IN PROGRESS.

## Current capacitor acceptance tool — 25 October

Implemented a source-bound effective-capacitance budget with12 passing analytical tests and explicit synthetic CLI pass/fail checks. Actual current bank data returns **INCOMPLETE_EVIDENCE**, not a pass based on98µF nominal. Minimum/maximum condition-specific bounds, bypass selection and stability/rail tests remain open. [Current evidence and commands](phase27-electrical.md) and [power interpretation](../hardware/docs/power-qualification.md) separate the1S LC budget from extended low-duty operation. No parts, production circuitry, PCB, Fusion or firmware changed. Goal active/incomplete; DESIGN IN PROGRESS.

## Current discharge-part completion — 25 October

Selected/documented high-power100Ω parts for existing R43–R45 in the three production sheets and both BOMs, preserving all values/connections/footprints/PCB bytes. Rating and RC-model checks are separate from physical timing/thermal qualification; the stock land differs from the vendor recommendation and remains a documented layout-review item. Fresh ERC0/150 expanded0/155; DRC0geometry/341unconnected/**81parity**, including three added unsynchronizedMPN fields. [Evidence and current commands](phase27-electrical.md). R11 alone remains without an exact resistor part; capacitor/major-component, battery, keyboard and layout gates still prevent prototype release. Goal active/incomplete; DESIGN IN PROGRESS.

## Current static-resistor completion — 25 October

Completed23 further exact resistor assignments in five production schematic sheets and both BOMs, using ten verified manufacturer specifications. Existing values, connections, footprints and PCB bytes remain unchanged. Fresh ERC0/150, expanded0/155; DRC0geometry/341unconnected/**78parity**, including13 newly unsynchronizedMPN fields. The source-derived charge inhibit remains intact. [Part mapping, load-screen limits, evidence and current commands](phase27-electrical.md) distinguish procurement metadata from circuit/physical qualification. R11 and R43–R45 remain unselected for draft-indicator/pulse-load reasons; nine footprint gaps and all major battery/display/camera/motor/layout gates remain open. Goal active/incomplete, DESIGN IN PROGRESS.

## Current routine-passive completion — 25 October

Completed exact Yageo RC0603FR-0747KL metadata for existing R20–R26 and both BOMs, preserving47k values, footprints, pins, nets and all PCB data. [Electrical evidence and current commands](phase27-electrical.md) document the manufacturer specification and exact delta. Fresh ERC0/150, expanded0/155; DRC0geometry/341unconnected/**65parity**. Seven added parity entries are missing MPN fields on the unchanged PCB; synchronization remains owner-controlled.198references/537memberships/169nets and nine footprint gaps remain. No motor/battery/display/interface choice, charging permission or physical acceptance was added. Source tracker now correctly records the already-integrated U401 flash and current unapproved stepper studies. DESIGN IN PROGRESS; full objective active/incomplete.

## Current part-export verification correction — 25 October

Fresh native comparisons cover all26 current product STEP families: **25 exactly match current v12 solids; the camera-end keeper has a small curved-surface translation discrepancy**. Direct source export reproduces it, independently of the cropped review. Bidirectional41×41 surface samples measure a maximum sampled distance0.000111339mm; this is not a continuous error bound or approval to waive exact comparison. Five native comparator fault checks pass, including a hidden internal-cavity defect with unchanged bounds. The current export metadata now states the actual25/26 scope; its old bytes remain onD:. [Evidence, commands and limits](phase27-mechanical.md). No product/PCB geometry or electrical change. DESIGN IN PROGRESS; the full home-buildable objective remains active.

## Current endpoint packaging and force findings — 25 October

Actual Fusion checks tested four conservative sensor envelopes against saved v12 and49 rigid camera poses. Both PCB-side trials conflict; two bracket-side trials clear the sampled rigid scope by a minimum0.205913mm, excluding actual mounts, magnets, wiring and process allowances. No position or sensor is approved. Exact legacy D2LS documentation shows NO contacts, so it cannot silently replace the proposed NC endpoint. D2F force/microload and DRV5023 startup/field/power/harness risks remain open. The inherited motor-force screen shows why contact force matters but does not qualify a motor.

The native derived review was saved/reopened and its driving edit restored. Its STEP remains **PARTIAL**,32/33 exact comparisons passing with a retained camera-keeper difference; blank inspection captures are rejected. Detailed source evidence, limits and commands (archive reference `phase27-stepper-driver.md`). No product or production electrical changes; J1/537 memberships/unchanged PCB invariants freshly pass. Fusion's existing v12 window was restored without restart or design edits. **DESIGN IN PROGRESS**, full objective active/incomplete. Next: actual sensor/magnet/mount/trip-distance evidence before further interlock integration; preserve the remaining battery, keyboard-stack, display/camera/power and owner-layout gates.

## Current endpoint interlock increment — 25 October

Implemented a native isolated NC-contact/direction input to the existing timer/fault-latch studies. Actual ERC0/0,18 IC-terminal checks,32 static logic cases and11 test methods passed;10 wiring mutations were rejected. Endpoint trips/bounce/reversal were exercised against the existing ideal latch model. This is not production integration or physical stopping/force proof. Exact NC parts, rails/edges, reset/re-arm, independent power/force source, motor polarity and architecture simplification remain open. The old unqualified NO endpoint/placeholder-footprint rows are explicitly non-implementable for this policy. [Circuit and boundary contract](../hardware/rev1/proposals/phase27-motor-endpoints/README.md). Production PCB, schematic, Fusion and firmware remain unchanged. **DESIGN IN PROGRESS.**

## Current motor-permit fault comparison — 25 October

Implemented a native isolated KiCad dual-timer alternative to the prior open-RSET failure. Independent SET/DIV networks and ANDed windows bound one frozen-HIGH timer in13 ideal logic tests; actual ERC0/0 and41 connected IC-terminal checks passed. Ten deliberate wiring mutations were rejected. The model still reproduces unsafe shared-gate and dual-timing failures; this is not a completed safety design. Extra cost/parts, reset/re-arm, rail/logic propagation, endpoint/obstruction/force policy and physical testing remain open. No production part was adopted and no PCB/Fusion/firmware change occurred. [Circuit, exact scope and comparison](../hardware/rev1/proposals/phase27-motor-permit/dual-timer/README.md). **DESIGN IN PROGRESS.**

## Current keyboard vertical-stack finding — 25 October

All49 native key stops were probed with196 exact-solid clear/blocked checks, preserving saved v12 and PCB bytes. The manufacturer drawing and actual pad-copper datum reveal that the rigid key/switch stack does **not** close the catalogue height-tolerance screen: using the existing fixed0.05mm solder assumption gives rest gaps from-0.04mm preload to0.16mm, while available rigid key travel is0.20–0.24mm. Nominal0.15mm switch stroke is not a guaranteed closure or safe compression limit. Do not fix this by simply lengthening stems or increasing travel.

Created actual native single-key parts from the current SW10 key/front/guide, with editable press/lift parameters, three STEP/STL parts, native reopen/motion/exact-restore checks, three exact STEP comparisons and three mesh checks. These local samples support dimensional/actuation development, not full structural or physical qualification. [Keyboard evidence and procedure](phase27-keyboard-alignment.md) records the source drawing, interval calculations and exact supplier/measurement requirements. All artifacts remain onD:. **DESIGN IN PROGRESS**, with vertical stack closure now an explicit gate alongside the44 owner-controlled XY moves.

## Native keeper process-fixture increment — 25 October

Actual Fusion-built local specimens now reproduce the saved v12 keeper and channel, with0.02/0.10/0.20 mm per-side vertical slot options. The small native fixture has34 parameters/64 timeline entries; native reopens, a restored driving-parameter edit, all four exact STEP comparisons, four STL checks,51 release poses and three deliberate roof-collision detections passed. Files stay on the SD card to conserve laptop disk space. [Mechanical evidence and physical fit-test instructions](phase27-mechanical.md) define scope and limitations. The full calculator remains saved/unmodified v12; PCB and production schematic are unchanged. Physical process/strength/switch-overtravel qualification and the existing electrical/battery/layout gates remain open. **DESIGN IN PROGRESS.**

## Current PCB/Fusion milestone — saved native v12, 25 October

The existing **pop!calc v12** is saved/reopened with217 parameters/1,706 timeline entries. Native probes exposed six keeper-pin binding conditions; the revised longitudinal windows provide0.40 mm clearance and roof openings0.50 mm, with wider blades/supports preserving material. Transverse locking and vertical key-stop fits remain unchanged. Only front/six keeper instances changed; all other declared geometry is exactly preserved by native solid comparison.

Actual checks passed:102 v12 registration probes,209 service poses/13 lock cases, actual window-face measurements, restored driving-parameter edit, three changed STEP and three complete native archive reopens,33 current STL checks,49 key/opening/guide centres and the six case-fastener geometry checks. Fresh49-pose v11 camera motion evidence is carried forward with a native v12 material-delta separation proof; no new complete v12 sweep or physical qualification is claimed. [Current mechanical evidence and views](phase27-mechanical.md) records exact scope and recovery paths.

Canonical/review native files and the26-family part set are updated. The four-layer PCB is byte-identical and electrically unrouted; the owner's44 switch moves and layout remain untouched. Revised six mechanical height reservations are review-only. Battery conflict, tight vertical fits/switch overtravel, strength/process and component/interface gates remain open. Firmware stays parked and the815-artifact full package is historical. **DESIGN IN PROGRESS; the full home-buildable prototype objective is not complete.**


## Approved connector integration — 25 October 2026

Owner approval **“Approve J1 connector only”** has been implemented: GCT USB4105-GF-A and the reviewed stock footprint are assigned in the production schematic and both BOMs. All electrical pin memberships are preserved. ERC **0/150**, expanded **0/155**; DRC **0 geometric violations / 341 unconnected items / 58 parity findings**. Nine schematic footprints remain unassigned. The four-layer PCB is byte-identical and electrically unrouted. Exact recovery copies are on D:. [Integration report](phase27-j1-integration.md) includes reproducible checks and the remaining connector/plug fit and USB power/protection gates. Firmware remains parked; the full Phase27 goal remains incomplete.


**DESIGN IN PROGRESS. Not ready for board fabrication or complete home assembly.** This is the single Phase 27 completion plan; the electrical, firmware, keyboard and mechanical notes are supporting evidence. No physical device was powered, programmed or tested. No purchase/order, electrical part substitution, PCB move, route, via, zone, outline or layer change was performed.

Last fully validated development package: `archived evidence/releases\popcalc-rev1-prototype\` on the SD card. Later working-tree changes are not automatically covered by that package. Firmware development is now paused under the owner's explicit PCB/Fusion-first priority; the live handoff records its incompletely validated LittleFS checkpoint.

## Latest PCB/Fusion-first increment — 25 October

**Saved existing pop!calc v11:208 parameters/1,640 timeline entries.** Six removable guide-keeper blades, front channels and rear locking pins now provide a native prototype retention mechanism without the rejected shallow guide-screw joint.209 service poses and13 expected lock cases passed; actual face clearances and a restored parameter edit were checked. The canonical native archives and current26-family export set are updated, with recoverable v10 copies on D:. All33 STEP files, current native archives and33 meshes passed their applicable reopen/topology checks. Source geometry comparison uses native Boolean differences and rejects a deliberately introduced internal defect. See [mechanical evidence and native cutaways](phase27-mechanical.md).

The PCB remains byte-identical. Six explicit component-height reservations were prepared for the owner's manual placement review, without copper keepouts or board edits. All49 key/opening/guide centres match. The44 switch moves, battery conflict and electrical-component/interface gates remain open. New keeper fit/strength and its0.04 mm nominal guide play require process and switch-overtravel qualification; this is not manufacturing release. The USB4105-GF-A J1 connector-only approval was subsequently received and implemented; see the current increment above. Firmware remains paused. The815-artifact package is historical, not a claimed current full release.

## Preceding PCB/Fusion-first increment — 24 October, late evening

The production PCB and the saved calculator remain unchanged. A fresh native KiCad four-layer substrate export was reopened in Fusion and matches the existing board reference within numerical precision. A second native export includes normal-thickness pad copper; all **196 pads on SW1–SW49** were individually matched against KiCad's actual pad coordinates and layer assignments. The saved transform puts their copper face at **Z5.01 mm**. With the existing nominal switch/solder assumptions, the current stem end at4.25 mm leaves **0.06 mm**, rather than proving a0.045 mm positioning defect. This supersedes the substrate-only conditional datum warning; solder, switch, process and permissible overtravel still need measurement. No stem length or switch position was changed. Eight tests verify the comparison and rejection of injected side/coordinate/rotation/missing/duplicate-copper faults.

Actual native guide-retention specimens now exist on the SD card: `archived evidence/phase27-guide-retention\popcalc_guide_retention_fit.f3d`. Six STEP files were reopened in Fusion, six STL meshes passed topology/dimension checks, and the19-parameter/78-entry native model survived a restored driving-parameter edit. This is a local joint test fixture, not a replacement calculator enclosure. The proposed short screw arrangement has only0.5 mm nominal thread-major overlap; it is **not adopted or qualified**. Do not infer plastic-joint torque from a screw manufacturer's limit. The initial overlapping specimen layout was preserved on D: and corrected using creation-time occurrence transforms. See [mechanical evidence](phase27-mechanical.md).

Fresh electrical audit again reports **ERC0 errors/150 warnings, expanded0/156; PCB DRC0 geometric violations/341 unconnected items/58 parity findings**. All23 protected production files match the baseline. The44 switch moves, ten unassigned footprints, battery conflict and component/interface decisions remain open. Existing pop!calc v10 remains clean/saved with195 parameters and1,526 timeline entries. The815-artifact package is a prior checkpoint; the new SD artifacts and paused firmware changes are not represented as a fresh full release.

**Prior fully validated checkpoint, 24 October evening:** actual baseline JPEG viewing and the bounded image renderer pass **1,465 native and 1,465 UBSan assertions, CTest 1/1**. The existing flash-schematic integration is preserved. Fresh `hardware/validation/phase27-current/` evidence covers **198 references, 537 pin memberships and 169 nets**, ERC **0/150** (expanded **0/156**), DRC **0 geometric violations / 341 unconnected items / 58 parity findings**. Existing Fusion **pop!calc v10** is saved, **195 parameters / 1,526 timeline entries**; the current 49-pose camera sweep, 31 STEP reopens, three native archive reopens and 31 STL checks passed. This was the last fully packaged checkpoint; later source changes have not been repackaged or fully validated. [The agent handoff](AI_HANDOFF.md) records subsequent live work. Earlier checkpoints below are historical.

## Implemented in this milestone

The existing native Fusion design and the working calculator were preserved. New work closes specific defects and produces actual reusable files:

- Fresh source-derived electrical/net/land/DRC evidence, a 188-reference parts review and a staged home-build/bench guide.
- Exact 49-key Fusion/opening/guide comparison and a reviewable 44-switch coordinate proposal. The host simulator now uses the expanded layout, uniform circular scaling, and a generator that retains it.
- Shared, allocation-free camera-motion safety control and real application integration, with explicit unavailable physical hardware. Endpoints, deadlines, cancellation, policy and failed-stop behavior are covered by regressions. No imaginary motor/sensor driver was added.
- Current native Fusion part exports, process-fit specimens and topology checks. Detected zero-ligament camera mounting/clamp defects are corrected in the native model; measured clearances and motion validation are recorded in the mechanical note.
- A reproducible, checksummed development package, now on the SD card at `archived evidence/releases\popcalc-rev1-prototype\`. It contains real source/evidence and development binaries; it deliberately has no fabrication release, Gerbers or order-ready BOM.

See [firmware results](phase27-firmware.md), [electrical evidence](phase27-electrical.md), [keyboard alignment](phase27-keyboard-alignment.md), [mechanical work](phase27-mechanical.md), [home-build procedure](phase27-home-build.md) and [exam boundary](phase27-exam-threat-model.md).

## Validation before the 24 October continuation

| Check | Executed result |
|---|---|
| Native / UBSan | 1,166 assertions each; baseline was 1,081 each |
| CTest | 1/1 passed |
| Keyboard/process / scheduling / resolution acceptance | 39 / 19 / 15 passed |
| UI/API / independent mathematical references | 158 / 65 passed |
| Keyboard geometry fault-injection suite | 18 tests passed; all 49 identities and actual browser circles checked |
| ESP32-P4 rev3 / legacy / diagnostics | Cross-compiled; application sizes 554,560 / 553,104 / 559,920 bytes; no flashing |
| Electrical | ERC 0 errors/150 warnings; expanded 0/156. DRC 0 geometric violations, 341 unconnected items and 47 parity findings |
| Mechanical | 49 discrete camera positions; 31 STL topology/dimension checks; 31 STEP reopens and two native Fusion archive reopens |
| Package integrity | Eight fault/path/tamper tests plus complete artifact/source hash verification |

The new control tests found and corrected lost-transport shutdown fault reporting and the command-path shutdown/sleep policy bypass. Build fingerprints were expanded to include the compiled generated keymap, CMake/Kconfig and resolved target configuration, then builds/tests were rerun. Earlier incomplete fingerprint records and failed intermediate CAD mesh checks are preserved separately. AddressSanitizer was not repeatedly retried with the same previously unsupported Windows linker setup. There are no newly claimed physical performance, safety, RF, endurance or assembly results.

## Completion milestones and acceptance

| Milestone | Current state | Concrete next deliverable and objective acceptance |
|---|---|---|
| M1 Architecture/parts | PARTIAL | Owner-approved exact display/camera support, finished protected battery/NTC, motor/driver/end-sensing, side-control function, flash circuit and service connectors. Every choice needs manufacturer pin/rail/height/current evidence and conflict-free GPIO allocation. Four-layer unified PCB is final. |
| M2 Schematic closure | BLOCKED by M1 | Implement each approved circuit, check exact net deltas and native symbol/land mapping; close genuine isolated interfaces and part gaps. ERC alone is insufficient. Charging stays inhibited. |
| M3 Mechanical completion | PARTIAL / CAD verified scope | Current native design, repaired mount features and fit-study exports exist. Close battery, actual motor/nut/thrust support, dynamic flex, switch seating datum, guide-retention process/strength, multi-pin fits and switch-travel limits using real parts/process data. Recheck motion, service and saved native geometry. |
| M4 PCB manufacturing preparation | BLOCKED / new Quilter candidate job active | Current one-sided full-layout job `6adee4d3392facf666ab1fe4` (`popcalc Rev1 one-sided SMT review 2026-10-26`) uses the 189-component, 139-to-place, 554-pin unified four-layer input. At 05:46 UTC its live page showed 7/9 steps and no results yet. The job has the 49 diode/switch groups, one-sided SMT preference, USB 90 Ω target, 22 reviewed bypass assignments and U4/L1/C9/C13 converter grouping. Verified constraints are 0.20 mm minimum width and clearance, 0.50/0.30 mm via/drill, 0.50 mm board margin, 0.60 mm component clearance; no fabricator is selected and these are not qualified production capabilities. Power-net current rules and pours remain off because the load allocation is not qualified. Older saved candidates 1 and 6 fail single-sided SMT and native DRC and are rejected. Validate returned output for one-face SMT, connectivity, all fixed key targets, converter grouping, stackup, clearances, mechanical alignment and native DRC before adoption. PCB parity, TPS63070 land spacing, high-speed returns, load/thermal checks and manufacturing remain open. |
| M5 Functional firmware | PARTIAL / host tested and cross-compiled | Shared scientific/graphing/runtime/persistence and host photo repository/gallery/export work is tested. Integrate verified physical display/keypad, selected camera sensor/carrier, motor driver and the physical photo filesystem/export transport. Demonstrate identified hardware execution; missing peripherals must continue to fail explicitly. |
| M6 Fabrication/build package | PARTIAL / development handoff | Current package has native CAD, fit-study STEP/STL, source, test evidence and development binaries. Release fabrication/paste/placement and final print/drawing/BOM data only after M1–M4 and process review; verify every artifact against source hashes. |
| M7 Hardware bring-up | NOT EXECUTED | Record actual board/module/silicon identity, unpowered inspection, isolated bench rails, headless startup, then separately qualified peripherals. Follow the staged guide; no step assumes the previous one passed. |
| M8 Prototype acceptance | NOT EXECUTED | Pass every agreed offline calculator, physical keyboard/display, graph, persistence, bounded camera capture/lift/gallery/export and recovery test on real hardware. Record current, force, temperatures, endurance, sleep/wake and serviceability separately from software/CAD. |

## Current release blockers — exact decisions

1. **Battery:** `605090` is not a selected finished protected pack. The illustrative 6.5mm pack still overlaps the rear wall by 0.3mm / 1350mm³. Nominal PCB/rear allocation leaves 6.6mm gross; two illustrative 0.2mm gaps leave 6.2mm before any additional supplier allowance. Obtain a controlled PCM/NTC/harness/expansion drawing. Do not compress a cell, thin the case or change exterior dimensions to hide it.
2. **Display:** confirm exact V3-0 FPC contact face/thickness and unused contacts, panel rail/current/sequence/reset limits and LED maximums. Approve final connector and power/backlight implementation. Existing isolated FH12/TPS61165 review is useful but unapproved.
3. **Camera:** selected Seeed 114992267 replacement head lacks a verified public numbered raw-head implementation. Obtain head/mating pinout, carrier/clock/rails and mechanical data. IMX219 firmware support and the repeated-flex interconnect are independent missing deliverables. Do not infer a head pinout from Raspberry Pi's stationary host ribbon.
4. **Motor:** approve a documented stock/custom motor-screw-nut support assembly and a protected driver/end-sensing arrangement from measured load and available volume. Existing FAULHABER options are comparisons with reach/nut/bearing collisions and unqualified force assumptions, not adopted parts. GPIO51's single position signal is not two endpoints plus obstruction protection.
5. **Photo flash:** the existing `bf1976f` commit integrates W25Q512JVEIM on CLK12/MOSI13/MISO34/CS53 into the production schematic. Current netlist and ERC were rechecked against that integration; the unchanged PCB has not been synchronized. Exact purchased-module/JTAG policy, power/reset/sleep and partial-power fixture measurements, physical filesystem endurance and export remain unqualified. Pull-ups are neither isolation nor overrides of actively driven LOW. The existing16MiB boot flash is retained. Schematic integration alone does not close these hardware gates.
6. **Power button:** mechanical control exists. Approve soft request/light-sleep versus latched-off behavior, exact switch/land/notch and compatible bias/domain. SW53's maintained regulator-OFF function is not interchangeable with a momentary wake input. No GPIO48 allocation was implemented.
7. **Layout:** the user has explicitly authorized Quilter to assist with PCB placement and routing. The live job is constrained to a unified four-layer board, single-sided layouts, 0.20 mm minimum trace clearance and uploaded fabricator limits. Its output is not yet available; no candidate has been adopted. Any returned candidate must pass native KiCad checks for one-face SMT, all key positions, net integrity, critical layout and DRC. The TPS63070 0.15 mm land-clearance exception still requires fabricator approval before any rule change; do not relax global rules.

The ten unassigned footprints and **48** currently absent PCB references are enumerated in `hardware/validation/phase27-current/`; the older38 count predates the flash circuit. No overall project completion percentage is used.

## Reproduce and inspect

From `C:\Users\michael\Documents\GitHub\popcalc`:

```powershell
python hardware/tools/phase27_electrical_audit.py --current
python hardware/tools/phase27_parts_review.py --current
python hardware/tools/phase27_keyboard_alignment.py --browser-report hardware/validation/phase27/keyboard-preview-browser.json
python hardware/tools/phase27_keyboard_alignment_test.py
python firmware/tools/phase27_validate.py native
python firmware/tools/phase27_validate.py acceptance
python firmware/tools/phase27_validate.py live
python firmware/tools/phase27_validate.py target
python hardware/tools/phase27_validate_meshes.py
python tools/phase27_package.py --package archived evidence/releases\popcalc-rev1-prototype
python tools/phase27_package.py --verify --package archived evidence/releases\popcalc-rev1-prototype
```

The separate keyboard `--assert-aligned` gate intentionally fails while the 44 old PCB placements remain. Native Fusion scripts require the running local Fusion/MCP service and the stated source version; do not rerun one-shot construction/repair scripts on their finished result. See the mechanical instructions for read-only and reopen checks. No validation command here flashes hardware or generates fabrication data.

The release manifest lists each copied artifact's original source, size, SHA-256 and qualification status. `--verify` rejects changed sources or damaged copies. Rebuild after intentional source changes. Historical failed intermediate CAD runs remain identifiable in raw logs; final passing evidence is listed explicitly in the relevant report.

## Baseline and modified-file accountability

The original native calculator is preserved at `hardware/mechanical/fusion360/Phase27Prototype/baseline/popcalc_before_phase27.f3d`, with the prior cloud version recoverable. Electrical auditing fingerprints all 23 production source/library files and proves they are unchanged. Firmware baseline logs/source hashes and exactly recovered prior source files are under `firmware/validation/phase27/baseline/`; its recovery manifest states the limited coverage instead of claiming a full pre-edit checkout. The exact original keymap is `hardware/validation/phase27/keyboard-keymap-before.json`. The original preview and generator files were not backed up or Git-tracked before editing; no byte-exact recovery claim is made for them.

The exact source/artifact inventory (archive reference `../hardware/validation/phase27/files-created-or-modified.json`) records the local modified files and new outputs with hashes. The package manifest separately inventories every copied deliverable. All changes remain local. Existing untracked work is preserved, and no commit/reset/push was made.

## Next practical physical work

First resolve supplier/owner decisions above, then fabricate **small fit/actuation and power/flash fixtures** before a complete calculator. The newly generated process coupons can measure a chosen printing/finishing process; they cannot qualify an unselected battery, cable or fastener. Professional SMT assembly of the eventual released main board is the recommended route; final assembly/service can occur at home. Full-board ordering and battery operation remain gated by the current electrical/layout/mechanical blockers.

## Continuation — 24 October 2026

The reposted Phase 27 brief is byte-identical to the previous one. This increment continues independent implementation without reopening the approved four-layer architecture or changing owner-controlled placement/routing. Production KiCad and the existing native Fusion geometry remain unchanged.

**Implemented at the earlier repository milestone:** portable JPEG-file repository; recoverable host storage; keyboard-accessible Camera and Photos pages; scrolling12-entry Apps menu; asynchronous catalog/verification/confirmed deletion; operation identities, cancellation and stale-result suppression; host import/export with no-overwrite export. The subsequent image-view increment adds real bounded baseline JPEG decoding; the earlier metadata-only limitation is superseded. Capture/motor/physical flash backends remain unavailable. No test image is presented as a camera capture. See [photo format, limits and recovery](phase27-photo-storage.md).

Two independent review findings were corrected before final validation: damaged-catalog fallback now remains read-only so a subsequent import cannot overwrite a hidden image/reuse its identity, and JPEG scans reject references to missing quantization/Huffman tables. Tests also cover allocation faults, torn/acknowledgement-lost commits, stable-ID deletion confirmation, input during deliberately stalled I/O, policy changes and cancellation after a deletion has committed. A committed deletion is never represented as rolled back. Logical deletion and restricted-mode redaction are **not secure erasure or encryption**.

| Fresh validation | Actual result |
|---|---|
| Native / UBSan / CTest | **1,390 / 1,390 assertions; 1/1 passed**; prior baseline 1,166 each |
| Existing acceptance / scheduling / resolutions | **39 / 19 / 15 passed** |
| New real CLI / physical-key media workflows | **45 CLI checks / 30 process checks passed** |
| Existing live UI/API / independent math | **158 / 65 passed** |
| ESP32-P4 rev3 / legacy / diagnostics | **578,688 / 577,232 / 581,968 bytes**, all cross-compiled; none flashed |
| Source/build binding | All native/acceptance/live and three target source fingerprints match current files |
| Isolated STSPIN220 study | Native KiCad review; **ERC 0 errors/0 warnings**, 17 driver pin/net assertions and native land checks; unapproved |

The first target attempt correctly rejected misleading indentation under GCC's warning-as-error policy; source formatting was corrected without suppressing warnings, then all profiles passed. Intermediate compilation failures and pre-fix test results are not counted as successful validation. AddressSanitizer remains unverified with the previously unsupported linker setup; it was not retried without a compatible configuration. Native exception recovery tests do not establish allocation-failure recovery for the target's exception-disabled C++ standard-library operations.

Host media round trips measured separately after compilation completed: median **30.40 ms**, p95 **47.59 ms**, maximum **133.67 ms**. These include process dispatch and framebuffer/file delivery, not physical key-to-panel latency. The earlier concurrent-build run was slower and is retained separately. At the first 800×480 gallery snapshot, host C++ requested live/peak allocations were 779,712/790,160 bytes; host job/repository object sizes were 3,192/7,288 bytes. These are workload snapshots, not all-workload or device heap maxima. Cross-build rev3 sections include `.dram0.data` 14,094 bytes, `.dram0.bss` 108,504 bytes and `.iram0.text` 54,082 bytes; debug and dummy sections must not be counted as runtime allocation. Actual heap, stack, PSRAM, flash endurance and peripheral timing remain unmeasured.

**Hardware decisions narrowed, not adopted:** STSPIN220 isolated driver proposal (archive reference `phase27-stepper-driver.md`) exposes the required translation/default-off safety/rail-energy/GPIO decisions. The documented thinner VARTA 56427201022 pack has a 5.40 mm maximum finished thickness, PCM and NTC, but its 2 A continuous discharge rating is below the existing 2.32–2.61 A low-voltage peak assumption. It is not an approved replacement for the unresolved 605090 pack. See [electrical follow-up](phase27-electrical.md). Existing charging inhibition, display/camera/flash approvals, battery conflict and 44 PCB switch-coordinate mismatches remain open.

**Disk usage:** the repository, active installed toolchains, canonical source and native CAD remain on C:. Eleven downloaded archives and two historical flash-diagnostic build trees plus an older release backup were SHA-256 verified on `archived evidence/2026-10-24\` before their C: copies were removed: **3,743,069,123 bytes (3.49 GiB)**. New native compiler caches use `archived evidence/build-cache\zig` through a per-process environment setting. Exact paths/checks are in `hardware/validation/phase27-continuation/archives-offloaded.json` and `generated-directories-offloaded.json`. No unrelated SD-card contents were changed. Those relocated historical build caches may need restoring to their original paths or regenerating before reuse; they are not the current calculator builds.

The refreshed development package is generated and verified on the SD card at `archived evidence/releases\popcalc-rev1-prototype\`. The previous local package is historical; use the SD package and its manifest for this continuation. Reproduce without another large C: package copy:

```powershell
$env:ZIG_GLOBAL_CACHE_DIR='archived evidence/build-cache\zig'
python firmware/tools/phase27_validate.py native
python firmware/tools/phase27_validate.py acceptance
python firmware/tools/phase27_validate.py live
python firmware/tools/phase27_validate.py target
python tools/phase27_package.py --package archived evidence/releases\popcalc-rev1-prototype
python tools/phase27_package.py --verify --package archived evidence/releases\popcalc-rev1-prototype
```

For the new host tools, stop any preview using the same photo directory before importing/exporting:

```powershell
firmware/build-host-phase13/popcalc_photo_tool.exe --root D:\popcalc-user-photos import C:\path\original.jpg
firmware/build-host-phase13/popcalc_photo_tool.exe --root D:\popcalc-user-photos list
firmware/build-host-phase13/popcalc_photo_tool.exe --root D:\popcalc-user-photos export 1 D:\new-export.jpg
$env:POPCALC_PHOTO_DIR='D:\popcalc-user-photos'
$env:POPCALC_HOST_BINARY="$PWD/firmware/build-host-phase13/popcalc_host.exe"
python firmware/tools/preview.py --port 8767
```

From Calculate, physical SHIFT+HOME opens Apps; UP wraps to Photos, and the preceding entry is Camera. Photos UP/DOWN selects, `=` verifies, DEL then `=` confirms deletion, AC refreshes while idle or cancels active work. Camera exposes explicit motion requests and unavailable capture; it does not energise anything without an approved backend.

Full pre-edit source recovery is available in `hardware/validation/phase27-continuation/baseline/source-before-20261024.zip` (169 files, SHA-256 `576b6893fba05a2e9704734b602543a2ab751e85502d78fd9626dd1176df3903`). Earlier validation was preserved before refresh in `validation-before-20261024.zip`. Exact continuation source changes are in `hardware/validation/phase27-continuation/source-changes.json`; current results and protected-source hashes accompany it. The next implementation boundary is an owner-approved physical flash/filesystem and camera/motor/display circuit, then an identified-device fixture. No production integration or full-calculator manufacturing release is implied by the host features.

## Latest image-view, fit and reproducibility increment

- **Real pixels:** physical EXACT on Photos verifies and decodes the stored baseline JPEG through the existing storage worker. BACK/EXACT closes it; confirmed deletion remains separate. CRC failure, unsupported progressive encoding, cancellation, policy changes and shutdown do not publish partial/stale pixels. Original files remain intact. Capture, physical flash/filesystem operation and USB-device export remain unavailable.
- **Bounded rendering:** the RGB565 blitter preserves the previous rectangle raster byte for byte at all three resolutions, clipped/downscaled cases and the maximum 320×240 image. A 1,284-byte stack table replaces repeated per-cell coordinate division; no second image framebuffer is allocated. Same-process Windows/O1 benchmark, three warm-ups/30 samples: median **1,279.85 µs legacy / 117.55 µs blit**. These are CPU drawing measurements, not panel or device timings.
- **Separate file delivery:** writing the host PPM frame on the SD card took about a second in the recorded workloads. With the original JPEG/repository still on D: and only the temporary frame on C:, 320×240 / 1920×1080 / 3280×2464 fixtures completed in **57.47 / 100.72 / 109.76 ms** end to end on this laptop; worker read/validation/decode times were **3.19 / 54.00 / 75.55 ms**. These are individual observations, not guarantees or real IMX219 captures. The largest fixture was 1,083,826 compressed bytes; host requested C++ peak allocation was 2,035,496 bytes, excluding malloc/OS/stack allocations. See `photo-decode-workloads.json`, `photo-decode-SD-delivery.json` and native `render_bench.log`.
- **Persistence path:** optional `POPCALC_FRAME_DIR` moves only the replaceable preview frame. The original native session prefix and photo directory remain on the configured persistent medium. **11 real restart/path checks** passed; this is not hardware power-cut testing.
- **Fusion:** fastener seat/pilot/web changes provide 0.23 mm nominal maximum-head margin and 0.26 mm maximum-tip margin. Six candidate screw paths were rechecked on saved v10; only the two shells changed among the original 91 included physical parts. Existing USB CAD work is preserved. The battery's 0.3 mm conflict, 44 manual PCB switch offsets and real material/thread/flex qualifications remain open.

| Current validation | Actual result |
|---|---|
| Native / UBSan / CTest | **1,465 / 1,465 assertions; 1/1 passed** |
| Keyboard / scheduling / resolution acceptance | **39 / 19 / 15 passed** |
| Photo CLI / photo process / preview restart paths | **45 / 40 / 11 passed** |
| Live UI/API / independent math references | **158 / 65 passed** |
| ESP32-P4 rev3 / legacy / diagnostics | **595,776 / 594,320 / 650,480 bytes**; cross-compiled, not flashed |
| Package integrity/path/report gates | **28 tests passed**; package creation verifies actual copies against source hashes |
| Current electrical | ERC **0 errors/150 warnings**, expanded **0/156**; board unchanged, DRC **0 geometric / 341 unconnected / 58 parity** |

The first image target build exposed a portable integer-type mismatch; it was fixed with an explicit `uint32_t` template argument. A later concurrent build/Fusion-import run exhausted laptop RAM/pagefile. Native and target failures were retained, then all final checks were rerun sequentially with one build job. No compiler warning was suppressed and no global pagefile setting was changed. `build_host.py --bench` also needed its existing allocation-counter implementation linked correctly; the corrected executable was actually built and measured. ASan remains unverified under the previously unsupported linker configuration.

Build-input fingerprints are now **scope version 3**: native validation also hashes the executed Python tests, preview/benchmark tools and browser resource, preventing an older test implementation from validating changed tooling. Target scope retains actual embedded/build inputs. Final fingerprints, raw results and each target binary hash are rechecked during inventory/package creation. Historical failed runs and earlier scopes remain identifiable.

For a responsive preview with persistent data and large artifacts on the SD card:

```powershell
$env:POPCALC_SESSION_DIR='archived evidence/preview-session-phase27'
$env:POPCALC_PHOTO_DIR='archived evidence/preview-session-phase27\photos'
$env:POPCALC_FRAME_DIR="$env:TEMP\popcalc-phase27-8767-frames"
$env:POPCALC_HOST_BINARY="$PWD/firmware/build-host-phase13/popcalc_host.exe"
python firmware/tools/preview.py --port 8767
```

The scratch frame is about 1.15 MB at 800×480, plus a temporary replacement while writing; it is reused, not archived every frame. New build caches, large recovery exports and release packages remain on D:. Run `python tools/phase27_refresh_inventory.py` before rebuilding the SD package. Its inventory compares against the preserved previous manifest without claiming authorship of every observed change; the live agent handoff is intentionally outside the immutable release snapshot.

**Next engineering boundary:** finish the display rail/reset/connector and camera/motor/end-sensing choices from the existing integration netplan, obtain an actual finished protected/NTC battery drawing and resolve its fit/current requirements, then perform the owner-controlled PCB synchronization/placement/routing and identified-device fixtures. These are not closed by successful software tests or a nominal interference-free candidate scope. Rev1 remains **DESIGN IN PROGRESS**.

### Subsequent critical display-power work

The display netplan was checked against current manufacturer evidence. It incorrectly allowed the backlight boost on the proposed300 mA logic rail and treated necessary regulator capacitors as optional. The existing study point needs301.57 mA ideal input at3.1 V before any losses or panel-logic load; the option is rejected. Enable/partial-power and reset-grounding omissions were also corrected in the proposal.

The real isolated `phase27-display-logic` KiCad circuit/local symbol library now passes ERC0/0, five pin/net assertions and native numbered copper-geometry checks against the manufacturer drawing. It does not approve or integrate the regulator: the two capacitor footprints remain unassigned, and panel-current/headroom/sequence/reset gates remain open. The review BOM, exported netlist, rendered schematic and raw failed intermediate runs accompany it. Production schematics, PCB, charging controls, firmware and Fusion geometry were unchanged by this work. The next SD package refresh includes the corrected netplan and isolated circuit, with the earlier736-artifact checkpoint retained.

## Motor-logic implementation correction — 24 October

Further M1/M2 implementation found reversed translator direction straps, a filtered fault signal too slow for the proposed AVC input, and a pull-down that would prevent an active-low side button from changing state. These were proposal errors; they were not present in an adopted motor production circuit. Corrected the actual integration netplan and its supporting source notes, retaining the prior package for recovery.

`hardware/rev1/proposals/phase27-motor-logic/` now contains an editable native KiCad schematic, project-local symbols and TI example footprints, BOM/pin map, exported nets and rendered evidence. The candidate uses three outbound channels and one fault return with correct straps, Schmitt-conditioning proposals for fault and OE, default-low driver requests and a pull-up for the normally open side control. It assigns no GPIOs and adds no production parts. The exact raw-fault RC belongs to the existing stepper study and must not be duplicated in a future merge.

Actual checks: isolated ERC0/0;16 translator pin/net checks;128 static truth cases; two native numbered-land checks; and two regression-test methods covering the valid export plus12 rejected wiring mutations. This is static logic/connectivity verification, not analog or physical qualification. All23 protected production files and the PCB hash are unchanged; no firmware or Fusion geometry changed. The previous1465-assertion firmware checkpoint therefore remains current rather than being relabelled as a new run.

Motor/translator choice, Schmitt parts, passive MPNs/lands, actual bank loading and input/output edges still need approval/qualification. An independent default-off bounded motor permit, endpoints and obstruction strategy remain open; the new buffers are not that safety circuit. Battery fit, raw camera-head/flex evidence and owner-controlled PCB layout continue to block home assembly/manufacturing release. **DESIGN IN PROGRESS.**

## Independent motor cutoff study — 24 October continuation

Created `hardware/rev1/proposals/phase27-motor-permit/`: an actual editable isolated KiCad circuit with a non-retriggerable LTC6993-1 timer candidate, fault/timeout latch and output gating. The proposed permit can expire independently of a frozen MCU; a cleared fault cannot re-enable motion while ARM remains HIGH in the ideal logic model. It is an unapproved16-part study around a **qualified safety-input boundary**, not a completed endpoint/obstruction circuit or production integration. No production part, GPIO, PCB, firmware or Fusion geometry changed.

Executed native KiCad netlist/ERC/SVG export and30 connected IC terminal checks; **ERC0/0**. Thirteen ideal event-model tests passed, including rapid retriggers, frozen-MCU expiry, persistent/cleared faults, deliberate re-arm, cancellation and eight rejected wiring mutations. The model has no gate delays, brownouts, analog/current/force or real motor. All16 study footprints remain unassigned pending package/land/height/part review; the production footprint count is unchanged. The rendered schematic was inspected and its left-edge passive labels corrected before final validation.

The timing calculation correctly uses full-temperature±3% timer accuracy rather than the tighter25°C±2.3% headline. With initial1% RSET tolerance, the4.194304s nominal study window screens up to4.36334s before additional resistor drift/aging and startup/propagation budgets. This does not establish a safe pinch time or force. The non-retriggerable-1 must not be replaced by the retriggerable-2, which can extend a pulse indefinitely.

**Compatibility finding:** this candidate timer has no clear/cancel input. Cancelling motor output leaves its original window running; quick reversal has only the remaining budget. An approved window-idle handshake/guard or a different documented clearable timer is required before adapting the firmware backend. The regression reproduces this limitation. Do not bypass the permit with the direct STBY request or count this as a fully qualified motor design.

**Specific fault counterexample:** the manufacturer's SET description says an active pulse can persist indefinitely below approximately500nA ISET. An open RSET can therefore defeat the time limit. The13th model test records this unsafe case and shows only a separate safety-input trip stopping it. Passing that test means the vulnerability is reproduced, not that the circuit is safe. Do not recommend this as the sole fault-tolerant maximum-on protection. Resolve the timer/clear/open-component policy and actual force/endpoint design before selection; no part has been adopted.

The first native export failed with Windows paging error1455. It was preserved under the review's `failed-runs/`; the retry occurred only after a fresh observation showed available commit increase from about0.99GB to5.3GB. The sequential retry passed. No global memory settings or unrelated apps were changed. TI source PDFs/pages stay onD:. The official ADI PDF was readable through the web tool, but both local fetch paths failed; no local ADI hash or visual land verification is claimed. Existing firmware tests/builds were not rerun because their inputs remain unchanged; the final inventory/package check verifies those fingerprints.
## Current battery packaging evidence — 25 October 2026

Native Fusion trials now reject a simple0.3mm forward PCB shift: it clears the illustrative battery but collides with the LCD and front/support geometry. Rotating the6.5mm pack study also conflicts with shell/retainer geometry. Balancing it without moving the board leaves only0.05mm gaps. An inert6.2mm total-depth budget fits the current modeled scope with illustrative0.2mm gaps; real finished-pack, expansion, insulation, protection and current/NTC evidence remains required. [Native results and reproduction](phase27-mechanical.md). Saved v12, PCB and electrical sources remain unchanged. This closes the simple-shift hypothesis, **not** the battery blocker or full Phase27 objective. DESIGN IN PROGRESS.

## Current battery temperature gate — 25 October 2026

Implemented a source-bound BQ24074/direct-NTC compatibility check and eight passing analytical tests. It confirms the direct TS wiring and exposes why the thinner VARTA candidate's10k/B3380 label cannot establish its0–45°C charging limit: the explicitly assumed nominal curve trips hot near51.2°C. Exact supplierR/T/thermal data and a suitable temperature strategy remain required, alongside the2A load and finished-envelope limits. [Current battery evidence](../hardware/docs/battery-selection.md). No battery substitution, charging enable, schematic/PCB/native geometry or firmware change. Full Phase27 objective remains active/incomplete; DESIGN IN PROGRESS.

## 25 October 2026 — current state at 23:46 UTC

**PCB/Quilter:** the current authorized all-front SMT four-layer job is `6ade8a1094230abd45387ff2`, distinct from the earlier rejected routed candidates documented above. Its six placement candidates each show 28 passing placement checks; the live console is at **Router 33/39**. `Complete Board` remains disabled and no routed result is yet available. The user's 0.2 mm trace-clearance screenshot matches the submitted global constraint; keep it unchanged and record the TPS63070 0.15 mm pad gap as a local fabrication exception requiring review. Existing placement ZIP is incomplete. The production PCB is unchanged at SHA-256 `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. Continue the same job, then independently validate full archive, one-face SMT, KiCad netlist and DRC before any candidate is considered.

**Fusion:** revalidated saved `pop!calc v12` (217 parameters/1,706 timeline items) using `validate_current_fit.py --read-only`; no nominal physical-part or unintended shell-fastener interference in its defined scope. This is CAD-only and leaves the 605090 0.3 mm rear overlap, unqualified materials/fasteners and 44 PCB switch-coordinate mismatches open. A fresh exact B-rep USB study found current connector-body clearance only 0.045 mm to the bare substrate; an exactly centred trial collides with side retention by 19.3819 mm³; centre plus 1.4 mm outward clears retention by 0.35 mm but requires a new case opening and still has plug-envelope/shell/substrate interference. The port remains a review candidate; no Fusion/PCB geometry was changed. Details: [USB-C clearance study](phase27-usb-center-clearance.md), Quilter review (archive reference `phase27-quilter-review.md`), and `archived evidence/phase27-quilter-sync/centered-usb-native.json`.

## One-face PCB checker native-runtime follow-up — 25 October 2026, 23:5x UTC

The checker was not actually blocked by the installed KiCad; only the default `C:\Python314` lacks `pcbnew`. Found KiCad 10.0.5's bundled interpreter at `C:\Users\michael\AppData\Local\Programs\KiCad\10.0\bin\python.exe` and revalidated both the prepared one-face input and a known rejected routed candidate. `hardware/tools/phase27_check_single_side_candidate.py` now reports placement rule areas separately from copper pours, because KiCad exposes both through `Board.Zones()`.

Prepared input result: 189 references; 188 SMT on F.Cu, zero on B.Cu; four copper layers; 49-key positions, reference/net membership and outline checks pass; zero tracks, vias and copper zones; one F.Cu placement rule area. Input PCB SHA-256 remains `91795ddd846c6df4649b5736f6cb376ae2b80f8213964f01dacecd102bca8bc7f`. Known two-sided candidate 5.1 was correctly rejected with exit code 2 and 101 F.Cu/87 B.Cu SMT, while fixed keys/references/pad nets/outline/layer checks passed. Its 3,943 tracks/347 vias are unrelated to the front-only prepared source. Reports are `archived evidence/phase27-single-side-hard-constraint/verification-live.json` and `archived evidence/phase27-current-audit-20261025/known-two-sided-rejection.json`.

Reproduce with KiCad 10 Python, not the default system Python: `& 'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin/python.exe' hardware/tools/phase27_check_single_side_candidate.py <candidate.kicad_pcb> --reference archived evidence/phase27-single-side-hard-constraint/popcalc.kicad_pcb --report archived evidence/<candidate>-single-side-check.json`. This verifies side/keys/net membership/outline/layers; it does not validate electrical routing, DRC, high-current loops or mechanical fit. Production PCB hash remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`.

## Latest Quilter status — 26 October 2026

After the user enabled Edge file-URL access, Quilter successfully parsed the full KiCad project (12 files including the unified board and all hierarchical schematic sheets). Full-layout job `6ade96bf392facf666ab1fae` is running with the four-layer stack and all 189 components constrained to the front-side F.Cu placement region; the one-sided preference is enabled and fixed key locations are retained. At launch it had no results yet. The source PCB SHA-256 remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`.

Circuit inputs now include a reviewed 22-row bypass-capacitor table, U4/L1/C9/C13 switching-converter grouping and U3-to-J1 proximity hints for USB D+, D− and VBUS pins. Global 0.20 mm trace clearance remains unchanged; the TPS63070's 0.15 mm pad-spacing exception is still unresolved. Do not treat a Quilter candidate as accepted until it passes single-face SMT, fixed-key, connectivity, KiCad DRC and Fusion fit checks. See `docs/phase27-quilter-review.md` for details.

At 00:08 UTC on 26 October, full-schematic Quilter job `6ade96bf392facf666ab1fae` reached 4/9 compute steps. It still has no candidates; keep the run open and wait for results before reviewing or downloading anything.

### Quilter configuration and schematic-comprehension review — 2026-10-26 00:17:29 +00:00

The same active job 6ade96bf392facf666ab1fae remains at 7/9 with no candidate. Job Details still show one-sided layouts, 0.60 mm minimum component clearance, 0.20 mm minimum trace width and clearance, 0.60 mm via, 0.30 mm hole and 0.50 mm board margin. Read-only review of the submitted configuration confirms the switching-converter comprehension row is U4 / L1 / C9 / C13, and 22 bypass-capacitor assignments are present; the UI paginated them 10+10+2 and marks all inspected rows as user-confirmed confidence 101. The power-net table carries seven current limits (1.8 A for +3V3/BENCH_3V3/REG_3V3, 0.5 A for the four LCD/camera switched domains) with power-pour attempts disabled. This verifies job metadata only; source pins are blank in the table and no returned placement/routing/DRC has yet validated the design. No job was edited or duplicated. Production PCB remains byte-for-byte unchanged, SHA-256 E1DB459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3.

### Quilter candidate review — 2026-10-26 00:30 UTC

The user's screenshot confirms the minimum trace-clearance field is **0.20 mm**; the active job retained that value. The same job `6ade96bf392facf666ab1fae` has now produced six placement candidates. Each shows 26 successful PRC checks, one PRC warning, zero PRC errors, and Quilter's DRC panel says all checks pass. These are not native KiCad DRC results and do not validate routed connectivity.

The selected candidate views produced inconsistent TPS63070 U4/L1/C9/C13 distance readings while their previews were loading: one view showed L1 distances of 1.53 cm and 1.63 cm; later views showed 2.92 cm and 2.83 cm. The UI did not provide reliable evidence tying those readings to specific candidate numbers, so candidate ranking by that check is unresolved. Every displayed reading exceeds Quilter's 1 cm target. Output capacitor distances read 0.17 cm and input capacitor distances 0.29–0.34 cm. Treat the inductor proximity as a failed placement check on all reviewed candidates until a stable candidate-specific read proves otherwise.

The user-supplied 0.20 mm trace-clearance setting was not changed. The TPS63070's 0.15 mm pad-gap manufacturing exception remains separate and unresolved. No complete candidate archive has been received or accepted. A placement-3 export was initiated; the only local file observation at 00:31 UTC was an incomplete `.crdownload` file (163,795 bytes), not a valid ZIP, so no candidate has been validated. The production `hardware/popcalc.kicad_pcb` remains unchanged (SHA-256 `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`). Continue reviewing only the existing job; require full local KiCad checks and manual inspection before any candidate can be considered.

### Canonical PCB validation refresh — 2026-10-26 00:33 UTC

Ran KiCad 10 CLI DRC against `hardware/popcalc.kicad_pcb` with `--schematic-parity --severity-all --format json`, without zone refill or save. Result: **0 DRC violations, 341 unconnected items, and 81 schematic-parity issues**. This is the actual current canonical board baseline; it is still unrouted/incomplete and the parity findings are not cleared by the zero fabrication violations. Report: `archived evidence/phase27-current-audit-20261025/canonical-pcb-drc-20261026-0032.json`. The source PCB hash remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`, confirming the check did not modify it.

The Quilter job still shows six placements and no routed board available. The user's 0.20 mm minimum trace clearance remains in effect. The converter detail panel showed L1 distances between 1.53/1.63 cm and 2.92/2.83 cm across changing candidate views, but candidate-to-reading correspondence was inconsistent while previews loaded. All readings are beyond the 1 cm target; candidate-specific ranking is unverified. Quilter's own “all checks pass” label only covers its reported placement/DRC checks and does not negate this placement warning or the local KiCad unconnected/parity counts.

### 2026-10-26 00:43 UTC — 0.20 mm clearance confirmed; front-SMT input independently checked

The latest user screenshot again confirms **Trace clearance (min) = 0.2 mm**. Quilter Job Details show that same minimum; it has not been changed. Keep this as the global rule. Do not lower the global clearance to accommodate the TPS63070 footprint: its 0.15 mm adjacent-pad gap is a separate, unapproved local fabrication exception.

The active Quilter job `6ade96bf392facf666ab1fae` is still running after about 35 minutes. It displays six placement candidates, each with 26 successful placement checks, one warning and zero placement errors; no routed/final board is available (`Complete Board` remains disabled). Its submitted custom USB proximity entries are U3-to-J1 distances of 3 mm for pins A6, A7 and A4. The job has not advanced beyond 6 candidates / 140 components yet to place and 554 pins yet to route. Continue with this job only; do not assume these UI checks clear local KiCad errors.

Read-only checks on the exact one-sided review input `archived evidence/phase27-single-side-hard-constraint/popcalc.kicad_pcb` confirm 189 references, 188 SMT footprints all on F.Cu, zero SMT on B.Cu, four copper layers, all 49 key centres aligned to the current mechanical/native data (maximum centre delta approximately 1.5e-14 mm), zero tracks, zero vias, zero copper pours, and one placement rule area. Input SHA-256: `91795ddd846c6df4649b5736fcb376ae2b80f8213964f01dacecd102bca8bc7f`. This is a placement-only input, not a completed or manufacturable PCB.

Ran KiCad 10.0.5 native DRC on a separate copy of that one-sided input using the matching `.pro`, footprint table and project library, without refilling or saving the source. It reports **6 actual violations and 443 open connections**. Two errors are the TPS63070 U4 adjacent-pad clearances: required 0.2000 mm, actual 0.1500 mm (pad pairs 9/10 and 11/10). Four are J1 ground SMT pads A1, A12, B1 and B12 to the connector's NPTH mounting holes: required 0.2500 mm, actual 0.1944 mm. No rule was relaxed. The 443 open connections are expected from this zero-track placement-only file and are not comparable as a regression against the production board's 341 open connections. DRC report: `archived evidence/phase27-single-side-hard-constraint/front-smt-drc-review-20261026/drc.json`; production-board comparison report: same directory, `canonical-drc.json` (0 violations, 341 open connections, no schematic-parity run).

The production `hardware/popcalc.kicad_pcb` remains byte-for-byte unchanged at SHA-256 `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. No placement, routing, via, copper, outline, layer, or schematic changes were made. Before any placement-only candidate is considered, the J1 hole-clearance violations need a footprint/connector engineering resolution, and the TPS63070 fabrication exception requires an approved fabricator capability or alternate verified footprint.

### 2026-10-26 00:52 UTC — 0.20 mm constraint preserved; candidate-specific converter check

The user-provided Quilter screenshot confirms **minimum trace clearance = 0.20 mm**. The active job details continue to show that value; it was not edited. Keep the separate TPS63070 0.15 mm pad-gap issue as a local fabrication exception to resolve, never by reducing the global clearance.

Rechecked active Quilter job `6ade96bf392facf666ab1fae` in Edge. At 00:52 UTC it still showed six placements, 140 of 189 components unplaced, 554 pins to route, and `Running Router: 33/39 steps completed`; no completed board is available. Candidates 1 and 2 were individually inspected, and candidate 3 had already been reviewed in the same session. The U4/L1/C9/C13 converter group on candidates 1 and 2 reports L1 pin distances of **1.53 cm** on `/Power/REG_L2` and **1.63 cm** on `/Power/REG_L1`, both outside Quilter's 0–1 cm target. Its output checks are 0.17 cm and input checks 0.29/0.34 cm, within that target. Thus the observed converter-proximity issue is confirmed on at least candidates 1–3; do not rank or accept any candidate from the placement badge alone.

The job's review panel still reports one PRC warning per candidate and no PRC errors; this is not a completed electrical layout or a substitute for native KiCad validation. The global 0.20 mm setting remains unchanged. Production `hardware/popcalc.kicad_pcb` remains byte-for-byte unchanged at SHA-256 `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. The separate front-SMT placement review remains placement-only, with six native DRC violations (two TPS63070 0.15 mm pad gaps and four J1 ground-pad-to-NPTH-hole clearances of 0.1944 mm against 0.25 mm) and 443 open connections; do not treat it as manufacturable. Existing reports remain under `archived evidence/phase27-single-side-hard-constraint/front-smt-drc-review-20261026/`.

Next: continue monitoring this same Quilter job, inspect the remaining candidate-specific converter groups if the previews remain stable, and validate any eventual export locally for complete archive integrity, one-face SMT, fixed key locations, native DRC, connectivity and mechanical fit. Do not accept or import the candidate into the production board until those checks pass.

### 2026-10-26 00:59 UTC — all six candidate converter distances reviewed

Compared Quilter placements 1–6 in the same active job `6ade96bf392facf666ab1fae`. Candidates **1–3** each show the U4/L1 converter-inductor distances as 1.53 cm on `/Power/REG_L2` and 1.63 cm on `/Power/REG_L1`; candidates **4–6** each show 2.92 cm and 2.83 cm, respectively. All six exceed the configured 1 cm check. Input-capacitor distances (0.29/0.34 cm) and output-capacitor distances (0.17 cm) pass that check. Candidate-specific evidence now ranks 1–3 closer to the converter than 4–6, but none is acceptable without reviewing the actual power-loop geometry and completing placement/routing.

At 00:59 UTC the job still shows six candidates, `Running Router: 33/39 steps completed`, 140/189 components to place, and 554 pins to route. `Complete Board` is disabled; no complete routed design is available. A tooltip on candidate 3 reports that its placement candidate completed at 00:26 UTC in 19m30s; this is the candidate timestamp, not evidence that routing completed. The page continues to display the user-approved 0.20 mm minimum trace clearance. Do not lower that rule, adopt a partial candidate, or modify the production board. The canonical board hash remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`.


### 2026-10-26 01:04 UTC — router console checked

Expanded the console on the same Quilter job. It contains one informational record only: `Auto-detection skipped: comprehension entries copied from source job.` The console reports 0 errors and 0 warnings. This is not a router failure report. The live page still says `Running Router: 33/39 steps completed` after 57 minutes, with 6 candidate placements, 140 components to place and 554 pins to route; `Complete Board` remains disabled. No new job was started, no incomplete download was created, and the production PCB remains unchanged (SHA-256 `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`).


## Quilter PCB review update — 26 October 2026, 01:42 UTC

The active Edge job `6ade96bf392facf666ab1fae` finished at 01:39 and produced six routed-preview candidates. All display 99% Routed, but the job header still reports 140/189 components unplaced and 554/628 pins to route. Treat the candidate badges as candidate-local results, not full-board completion. Candidate DRC summaries: 1.1 (5 padstack collisions, 3 incomplete-net entries); 2.1 (4, 3); 3.1 (4, 3); 4.1 (4, 2); 5.1 (4, 2); 6.1 (4, 2). Candidate 5 has `/Power/REG_L2` inductor distance 2.92 cm/path 3.84 cm and `/Power/REG_L1` 2.83 cm/3.63 cm; these fail Quilter's 0–1 cm target. Its 0.17 cm output route passes the same check. Candidate 2 has the shorter observed switch-node routes but three incomplete-net entries. There is no clean candidate. The 0.20 mm trace-clearance setting is confirmed by the user and unchanged.

No candidate export was downloaded or imported while its action-time confirmation remains unanswered. No KiCad placement/routing was changed. Production PCB hash remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. A suitable review/export file and local native KiCad validation are still needed before any candidate can inform a production layout.

## Fusion saved-model revalidation — 26 October 2026, 01:44 UTC

Re-ran the Phase27 native Fusion fit validator against the active saved document. Fusion reports `pop!calc v12`, saved and unmodified. The native read-only check passed with 217 user parameters and 1,706 timeline entries; no model errors, physical interferences or unintended fastener interferences were found within the script's modeled scope. The report was written separately to `hardware/mechanical/fusion360/Phase27Prototype/reports/case-fastener-fit-recheck-20261026.json` so the prior report was preserved. The report's native model SHA-256 matches the current file (`4529fa2d77b8cb144fa91225264cea6d5202321f4143d33c2bb355de868d138e`). This verifies saved CAD geometry only; it does not establish strength, material/process tolerances or physical assembly. The 605090 rear-wall conflict, 44 PCB key-coordinate offsets, unqualified service fasteners and camera motor/driver/endurance remain open. No Fusion geometry changed.

## Quilter routing run — 26 October 2026, 04:07 UTC

The screenshot supplied by the owner confirms the hard 0.20 mm minimum trace clearance; the submitted job review also shows minimum trace width 0.20 mm. New job `6adecbcc94230abd45388022` uses the fixed, already-placed 189-component one-sided layout and has 554 pins to route. It uses the uploaded four-layer stack (F.Cu signals, In1.Cu ground, In2.Cu power, B.Cu signals); its USB pair is 90 Ω and all-layer computed profile is met. At 04:07 UTC it was live at PRC step 6/7, 2m15s after launch, with no candidate available. Do not infer route completion from progress. The saved Fusion v12 model was confirmed as the only open Fusion document, saved and unmodified; no CAD or PCB data changed in this check. See Quilter review log (archive reference `phase27-quilter-review.md`) and [agent handoff](AI_HANDOFF.md).

### 2026-10-26 04:09 UTC — routed candidate generation underway

Polled Quilter job `6adecbcc94230abd45388022` in its active page. At 04:09 UTC, elapsed 4m37s, it showed one placement and `Running Router: 8/9 steps completed`; the candidate view was still loading and the page said it was generating routed candidates from the pre-placed components. No route output or downloadable board was available. Keep waiting on this live job; do not interpret its single placement as a routed result. The source PCB remains unchanged.

### 2026-10-26 04:10 UTC — fixed-placement preview exposes regulator grouping failure

The live job `6adecbcc94230abd45388022` shows a single pre-placed board preview and is still `Running Router: 8/9 steps completed`; no routed board is available. Quilter's placement review reports 22 bypass-cap assignments, one U4/L1/C9/C16 converter group, 49 placement regions, one U3/J1 proximity rule and “All checks pass” for its design-rule check. The converter's more specific physics checks show that both U4-to-L1 switch-node pins are 15.3 mm and 16.3 mm from the inductor pins, exceeding the configured 10 mm maximum. Converter input/output pin-distance checks pass (2.9–3.4 mm input and 2.5–2.8 mm output). Treat this as a real placement-quality failure; the DRC pass is not a routed/connected board validation. The board view confirms the input positions remain the selected pre-placement layout. Preserve the routed job while reviewing a future placement-enabled input. Production PCB unchanged.

> **Fresh electrical checkpoint — 26 October 2026, 05:20 UTC:** Current KiCad 10.0.5 default ERC is 0 errors/150 warnings (all isolated-pin-label); expanded ERC with local libraries is 0/155, no ignored checks. Fresh production DRC with zones refilled in memory and schematic parity enabled is 0 geometric violations, 341 unconnected items and 81 parity findings; the production PCB hash is unchanged. The 81 count supersedes stale 58-count reports. This is not a routable or fabrication-ready board. Full logs and hashes are in `archived evidence/phase27-quilter-placement-input-audit-20261026/phase27-electrical-checks-current.json`. The current-source Quilter package passed its source/key/one-sided review checks, but its upload remains unsubmitted at the explicit Replace-files confirmation.

### 2026-10-26 — fresh Quilter workflow replaces stale candidates

Audited prior Candidate 6 (70 SMT parts on B.Cu, 55 DRC violations, 2 unconnected) and Candidate 1 (49 SMT parts on B.Cu, 148 DRC violations, 1 unconnected); both are rejected. Following the Edge file-URL permission change, created fresh Quilter project 6adee4d3392facf666ab1fe3 / job 6adee4d3392facf666ab1fe4 and uploaded the full placement-enabled 189-footprint board. It preserves the 49 key coordinates and J1, stages the remaining 139 parts for placement, and is four-layer with no copper, vias or routing. Quilter parsed all 12 project/schematic/board files. Configured the layer classes, min trace width/clearance of 0.20 mm, one-sided preference, 49 diode/switch groups and USB 90-ohm differential pair. GND is primary, pours off. The draft is currently at Circuit Comprehension; converter and bypass-cap CSVs and power-net current data remain incomplete. The browser bridge detached while opening the CSV chooser, so no route submission has occurred. Production board hash is still E1DB459DEA67AAB0E38242570BEBA51C0E358C71C99A5BA4FE945B04258E51B3.

### 2026-10-26 05:42 UTC — Quilter review run started

The active full-layout review is now running as job `6adee4d3392facf666ab1fe4` (`popcalc Rev1 one-sided SMT review 2026-10-26`). The user’s 0.20 mm minimum trace clearance is present in the saved constraints alongside 0.20 mm minimum width; single-sided SMT and 0.60 mm component clearance are enabled. The run includes the reviewed converter and 22 bypass-capacitor mappings. Power-net currents and copper pours remain unset because the product’s rail loads are not qualified. Quilter initially reported 0/1 steps complete and a typical 1–10 hour computation. This is not a completed placement, routed candidate or manufacturing validation. The production board hash remains `E1DB459DEA67AAB0E38242570BEBA51C0E358C71C99A5BA4FE945B04258E51B3`.

### 2026-10-26 05:45 UTC — Fusion v12 geometry re-audited

A read-only native Fusion run on the open, saved `pop!calc v12` reports 217 parameters, 1,706 timeline entries, zero feature errors, a 95 × 180 × 14 mm envelope, and 49/49 key centers matching the native case openings and guide bores. There are no overlaps in the selected physical solid set. The separate unqualified 50 × 90 × 6.5 mm battery study still overlaps the rear shell by 0.3 mm / 1,350 mm³, so battery fit is unresolved. No Fusion geometry, PCB placement or electrical design was changed. Detailed source report: `hardware/mechanical/fusion360/Phase27Prototype/reports/final-native-audit.json`.

### 2026-10-26 05:46 UTC — current Quilter job poll

The same job `6adee4d3392facf666ab1fe4` advanced to 7/9 after 4m20s; its page still says “no results yet.” No duplicate was started and there is still no candidate to inspect. The M4 row above now identifies this current job instead of the older process.

### 2026-10-26 05:48 UTC — exact Quilter input passes native one-sided identity gate

Using KiCad 10.0.5 `pcbnew` against the actual 26 October job input, the one-sided checker passes: 189 footprints, 188 SMT on F.Cu / 0 on B.Cu, 49/49 switch placements preserved, same references, pad/net assignments, outline and four copper layers. The input has no tracks, vias or copper zones and has one placement rule area. Receipt: `archived evidence/phase27-quilter-review/current-input-one-sided.json`. This is a baseline check, not candidate validation. The live Quilter job remains 7/9 with no output; the production PCB is unchanged.
