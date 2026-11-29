# Phase 27 — native Fusion repair and prototype fit files

> The Phase 27 assembly and split-shell concept below are historical. The local assembly and its shell exports were removed from the project. There is no current enclosure.

> Current stack note (9 November 2026): the PCB stack is now the JLCPCB 4-layer 1.0 mm JLC3313 allocation. Mechanical references below that assume a 1.6 mm board are historical and must be rechecked against the 1.0 mm stack.

## Fresh native Fusion audit — 26 October 2026

Re-ran the current model audit read-only in Fusion at 07:39 UTC. The active saved `pop!calc` is version12 with217 user parameters and1,706 timeline entries; no timeline errors. Its measured envelope remains95×180×14 mm. The audit confirms49 key caps align with49 front openings and49 guide bores; the key-guide sketch is fully constrained. The selected physical assembly scope has no modeled positive-volume interferences.

The separate unqualified 50×90×6.5 mm battery study still intersects the rear shell by **0.30 mm** over a 50×90 mm footprint (**1,350 mm³** overlap). The audit bounds the overlap region at device Z13.20–13.50 mm and places the study pack top at13.50 mm. This is a real nominal CAD clash in the candidate envelope. No battery compression, wall thinning or exterior-dimension change was made. A manufacturer-qualified pack and an approved packaging change are still required to resolve it.

A focused supplier check found a marketplace listing from Shenzhen Improve Battery for a nominal 605090 pack claiming 3.7 V / 3,000 mAh / 6×50×90 mm and a protection circuit, but it provides no dimension tolerance, PCM board outline, lead/connector envelope, NTC arrangement or swelling allowance ([listing](https://improvebattery.en.made-in-china.com/product/lKREIDXjfMUO/China-Improve-Polymer-Lithium-3-7V-Rechargeable-605090-3000mAh-Lipo-Batteries.html)). The manufacturer's current public [resource library](https://www.improvecn.com/download) exposes LiFePO4 system documents rather than a datasheet for that pouch pack. The nominal 6.0 mm thickness would move the study-pack top down by0.5 mm and yield only0.20 mm calculated clearance to the rear shell, before tolerance, protection/lead protrusions, adhesive or cell swelling. That is insufficient evidence to freeze the battery geometry or claim the clash resolved. The product listing is a sourcing lead; request a signed pack drawing and full electrical/safety datasheet before changing the Fusion battery reservation.

The refreshed native reports are `hardware/mechanical/fusion360/Phase27Prototype/reports/final-native-audit.json` and `hardware/validation/phase27/keyboard-native-current.json`. Previous report bytes are preserved on `D:\popcalc-offload\phase27-current-audit-20261026\`. Reproduce from the repository root with:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_current.py --read-only
```

This checks the saved Fusion model through the Fusion API; it does not qualify physical fit, battery swelling clearance, switch actuation, manufacturing tolerance or the camera mechanism. The native document remained saved and unmodified after the audit.

## Current export geometry audit — 25 October

Fresh native solid-set comparisons now cover **all26 current product STEP families against saved pop!calc v12**, not just reopened dimensions. **25 pass with empty differences in both directions.** The camera-end keeper is the exception: extra material0.000312719mm³ and missing material0.001356425mm³ on its curved outer top surface (approximatelyY0–1.5mm/Z12.5–14mm). Its source/STEP outer dimensions agree. Direct export of the original component reproduces the same result, so the cropped endpoint review is not its cause. Do not describe the current keeper STEP as exactly equivalent.

A41×41 trimmed-parameter grid on the sole NURBS face, in each direction, measured1681 points each. Maximum **sampled** surface distances are0.000111339mm source-to-STEP and0.000111335mm reverse. This is not a continuous maximum, an approved export tolerance or physical measurement; the exact-solid discrepancy remains recorded. The native design is authoritative. No case, keeper, fillet, PCB or other product geometry was changed to force a pass. This numerical export difference does not itself demonstrate a macroscopic fit conflict, and it does not resolve the separate battery/key-stack/component/process gates.

`reports/current-exports.json` now has a per-family current geometry audit and a25/26 summary. Its previous bytes are recoverable at `D:/popcalc-offload/phase27-endpoint-space/keeper-export-audit/before-current-exports.json`; the new audit binds that pre-update manifest hash. Historical source-native equivalence, STEP loading/bounds and mesh checks remain valid only for their stated scope. Older shorthand about33 exact STEP checks must **not** be read as a fresh exact comparison of all current product and coupon files. Separate process coupons were not rerun in this26-family audit.

Actual evidence onD: in `keeper-export-audit/`: `direct-roundtrip.json`, `current-family-geometry.json`, `keeper-surface-samples.json`, `comparator-fault-checks.json`. The comparison also passed five analytical native checks: identical solids; detection of an internal0.2mm cube removal with identical outer bounds; detection of an extra disconnected body; empty import rejection; acceptance of equivalent split solids. The initial missing optional manifest-hash-field failure was fixed and its partial result preserved. The five final checks are distinct; an initially duplicated empty-set check was removed.

Reproduce from the repository with saved clean v12 open:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_current_part_step_geometry.py
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/measure_camera_keeper_step_surface.py
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/test_current_part_step_geometry.py --read-only
```

The audit reports differences instead of presenting completion of the audit as an overall equivalence pass. The direct-export diagnostic refuses to overwrite its existing audit STEP. Each import is owned scratch, closed in `finally` with the saved original restored. No physical qualification, fresh manufacturing release, source CAD revision, firmware run or new electrical test is claimed. The separate endpoint review's blank viewport/capture remains unresolved and is not accepted visual evidence.

**Current keyboard stop-stack gate:** all49 native rigid stops were checked. The catalogue-based height-tolerance screen fails despite nominal CAD fit; see the [source-matched single-key parts, measurements and actuation procedure](phase27-keyboard-alignment.md). The wider-slot specimens below are not approved product corrections. No production geometry changed for this finding.

## Current v12 keeper process specimens — 25 October

Created a separate small **native Fusion fit fixture from the existing v12 mechanism**, leaving the calculator unchanged. Editable source, four STEP/STL parts, measurements and screenshot are on the SD card: `D:/popcalc-offload/phase27-v12-keeper-specimens/`. Native file: `v12-keeper-slot-process-specimens.f3d` (34 parameters,64 timeline entries). This is a local fit specimen, not a replacement calculator design or an approved production clearance.

The keeper matches the actual saved v12 solid exactly; the nominal channel support above the intact front skin matches a crop of the actual front shell exactly, using empty bidirectional native Boolean differences. Three channels test **0.02,0.10 and0.20 mm vertical clearance per side**. One/two/three small holes in the base identify them; the single common blade fits all three. The0.10 mm lateral gap, elongated rear-pin opening and0.60 mm roof thickness remain represented. The local base deliberately omits whole-case stiffness, guide contact, rear locking pin and neighbouring components.

Actually reopened the specimen native in Fusion, recomputed its timeline, changed/restored the driving gap0.02→0.04→0.02 mm and compared the restored geometry exactly. All four STEP exports reopened and matched their native solids exactly. All four STL meshes pass closed-edge, orientation and bounds checks. Native face measurements separately verify upper/lower slot gaps; the nearest distance on the0.20 mm specimen is0.10 mm because the side fit is tighter. **51 local inward-release poses** (0–4 mm by0.25 mm) are geometrically clear; three deliberately raised blades strike the roof and are rejected. This excludes pin retention and full product disassembly, which have separate prior evidence.

Two initial validator failures are preserved in the normal timestamped logs: first the incorrect assumption that nearest clearance always equals vertical gap, then a Fusion API rejection of mixed persistent/temporary distance arguments. Both checks were corrected; the final native run passes without skipping those tests. No physical fit, friction, load or printer accuracy result is claimed.

![Actual Fusion process specimens, one/two/three holes identify increasing slot gap](../hardware/mechanical/fusion360/Phase27Prototype/views/archived/phase27-v12-keeper-specimens/native-process-specimens.png)

For a later physical trial, make the specimens with the intended product material, build orientation, finishing and dimensional inspection process. Measure blade thickness, slot height, slot width and roof thickness before insertion; record actual clearances. Insert the common blade gently from the open side and compare drag, binding, repeatability and wear. Do not force a binding specimen or extrapolate local fit to whole-case strength. Record build settings and dimensional measurements with photographs. Any wider product slot increases guide freeplay and changes the roof/PCB envelope; it cannot be adopted before actual switch travel/overtravel and structural requirements are established. These specimens do not qualify the0.02 mm guide contact gap, rear-pin registration, roof load capacity or thermal/endurance behaviour.

Reproduce validation with the saved clean existing pop!calc v12 active in Fusion:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/verify_keeper_slot_specimens.py
python hardware/tools/phase27_keeper_specimen_meshes.py
python hardware/tools/phase27_verify_j1.py
```

`build_keeper_slot_specimens.py` is a guarded initial construction tool and refuses to overwrite its native output. The original calculator remains saved/unmodified as v12,217 parameters/1706 entries. PCB bytes and all approved-J1 schematic invariants were checked unchanged. No firmware changes were made.

## Current native v12 — guide-pin registration relief, 25 October

The existing **pop!calc** cloud design is saved and reopened as **v12**, same lineage, **217 parameters / 1,706 timeline entries**. The canonical `Phase26Prototype/native/popcalc_phase26_prototype.f3d` and established Phase27 review archive now contain this verified revision. Exact preceding native and part files are retained at `D:\popcalc-offload\phase27-guide-pin-relief\`. No PCB, schematic, component choice or firmware changed in this increment.

Actual native pin probes exposed a longitudinal assembly sensitivity in v11: all six pins clear at ±0.09 mm but interfere at ±0.11 mm; a0.15 mm offset produces0.025 mm³ overlap per pin. V12 elongates the keeper windows and roof openings along deviceY, while enlarging the blades/channel supports to retain material at the ends. The transverse withdrawal locks and existing vertical fits are preserved.

| Parameter / native fit | v11 | v12 |
| --- | ---: | ---: |
| Pin-to-window longitudinal clearance, each end | 0.10 mm | **0.40 mm** |
| Pin-to-roof-opening longitudinal clearance, each end | 0.10 mm | **0.50 mm** |
| Blade / window length alongY | 2.4 /1.6 mm | 3.2 /2.2 mm |
| Channel / support length alongY | 2.6 /4.0 mm | 3.4 /4.6 mm |
| Blade material beyond each window end | 0.4 mm | 0.5 mm |
| Transverse withdrawal-lock gap | 0.10 mm | 0.10 mm |
| Keeper/guide and vertical slot gaps | 0.02 /0.02 mm | unchanged |

Nine new named parameters drive real native features. All208 original parameter expressions remain unchanged. Native bidirectional Boolean comparisons prove the other90 declared occurrences unchanged, including the camera, PCB, display, rear cover and keys. Only the front shell and six keeper instances changed. This scope includes decorative legends:97 total declared occurrences contain202 BRep bodies;195 bodies in90 occurrences are unchanged and7 bodies changed. The service fixture omits99 legend bodies and tests103 remaining bodies. `scope-summary.json` clarifies the legacy construction field whose label says “solid_count” but counts occurrences.

**Actually executed checks:**102 pin-offset probes on v11 and102 on savedv12;209 v12 service poses and13 deliberately blocked lock tests; native measurements of both ends of all six window/roof openings; a0.40→0.45→0.40 mm parameter edit with propagation and exact restoration of all97 occurrences; three changed STEP reopens with zero bidirectional native differences; three distinct complete native archive reopens with matching parameters/geometry; and all33 current STL topology/orientation/bounds checks. The internal0.2 mm cube defect was again rejected by the geometric comparator. The current STEP provenance set contains three freshly reopened v12 families and30 hash-verified unchanged prior files, not33 new v12 reopens.

The current native key audit confirms all49 key/opening/guide centres, preserved PCB reference and180×95×14 mm exterior. The existing six case-fastener paths, bore/web dimensions and candidate screw envelopes were rechecked on v12 and rebound to the actual review archive. The calculator was saved and its exact cloud file reopened clean; no temporary tolerance or inspection pose was saved into the product.

**Camera evidence:** before the keeper correction, v11 passed a fresh 49-position native sweep at 0.25 mm intervals across 12 mm, including all six keepers. V12 preserves the camera feature definitions and original parameters. Native geometry comparison showed the added keeper/front material contained within tested clearance boxes, with a conservative 21.9175 mm lower bound at the earlier camera poses. That earlier result did not cover a fresh v12 sweep.

**Updated v12 camera sweep — 26 October 2026:** Reopened the saved `pop!calc v12` Fusion design and drove the camera slider sequentially from 0 to 12 mm in 0.25 mm increments, covering 49 poses. All sampled poses had zero timeline errors and zero positive-volume solid interferences. The camera-head Y position tracked commanded travel within 0.001 mm. The minimum conservative axis-aligned-box gap to the six P27 keeper parts was 23.6018 mm. Each batch restored its temporary parameters and closed/reopened the saved v12 cleanly. Detailed measurements are on the SD card at `D:\popcalc-offload\phase27-v12-motion\batches\camera-motion-sweep-v12-complete.json`. This is a discrete pose sweep, not continuous swept-volume, cable-fatigue or physical qualification.

Six revised component-height reservations are at `D:\popcalc-offload\phase27-guide-pin-relief\pcb-component-height-reservations.csv`: deviceX5–5.8 and89.2–90 mm, Y±2.3 mm about75/116/164 mm. The actual PCB transform maps to KiCad X+50.3/Y+9.33 mm. Gross F.Cu-to-roof space remains0.67 mm before solder, required clearance and tolerances. These are proposals for the owner's manual placement review, not copper keepouts or PCB changes.

**Still unqualified:**0.02 mm vertical fits, transverse registration tolerance, guide deflection, blade/roof/pin strength, material/process capability, thermal effects, wear, switch stack and permissible overtravel. The nominal stop-plus-guide-play bound remains0.24 mm; it is not an allowed switch rating. A6.5 mm pack study still overlaps the rear by0.3 mm/1,350 mm³. All44 PCB switch XY mismatches, finished-pack selection and actual camera/head/FPC/motor dimensions remain open. No physical testing or manufacturing release is claimed.

Current native inspection views were generated and visually reviewed. They use exact cropped Fusion solids with transparency; the released view omits the rear and PCB after their removal:

![v12 installed guide keeper, longitudinally relieved pin window](../hardware/mechanical/fusion360/Phase27Prototype/views/archived/phase27-guide-pin-relief/keeper-installed-native-cutaway.png)

![v12 keeper released4mm inward after rear and PCB removal](../hardware/mechanical/fusion360/Phase27Prototype/views/archived/phase27-guide-pin-relief/keeper-released-native-cutaway.png)

Evidence on the SD card includes `construction.json`, `service.json`, `dimensions.json`, `camera-delta.json`, `exports.json`, `reopen.json`, `mesh.json`, `publication.json`, `scope-summary.json` and `views.json`. The26-family current part set and native archives use established repository paths. The815-artifact full release remains an older checkpoint; parked firmware changes have not been presented as freshly validated.

Safe current checks from the repository root:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_current.py --read-only
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/validate_current_fit.py --read-only
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_guide_pin_fit.py --read-only
python hardware/tools/phase27_validate_meshes.py
```

`verify_repaired_motion.py` supports v11/v12 for a complete fresh sweep; it temporarily drives and restores the source, then reopens its exact saved cloud file. `relieve_guide_pin_registration.py` and `phase27_publish_pin_relief.py` are completed **one-shot** migrations, not rerunnable checks. Their recovery guards intentionally reject the finished state. Do not rerun the older v10→v11 one-shot scripts either.


## Historical native v11 — removable guide retention, 25 October

The existing **pop!calc** cloud document is saved and reopened as **v11**, retaining the same lineage. Its editable history now has **208 parameters/1,640 entries**. The canonical Phase26 native and Phase27 review native are updated; exact preceding archives and the incoming v10 model are preserved on the SD card at `D:\popcalc-offload\phase27-guide-keepers\`. The earlier v10 sections below are historical.

The existing guide now has six removable keeper blades in front-shell channels, with rear-cover pins preventing inward withdrawal. Stations are at deviceY75/116/164 mm on both sides. Only the two existing shell bodies changed; the other89 original physical parts retain their checked bounds/volumes, and six keeper instances bring the declared physical scope to97. Exterior180×95×14 mm, colours,49 keys/spacing, guide holes, PCB and camera geometry are preserved. No shallow guide-screw joint was adopted.

The first68 mm station collided with the side-button mount. Actual native interference rejected it; moving the keeper station to75 mm cleared that mount without moving the button or PCB. The final service test used exact assembly-context BRep copies and passed **209 discrete poses and13 deliberately blocked lock tests**. After power/harness/fastener release, remove the rear, battery/camera and PCB as required by the existing service sequence. Slide each blade4 mm inward before lifting it, then lift the guide after all six are removed. The tests cover the stated rigid paths; they are not continuous-motion, force or durability certification.

| Actual nominal native measurement | Result |
|---|---:|
| Keeper to guide / channel vertical fit | 0.02 /0.02 mm |
| Lock pin to keeper window | 0.10 mm |
| Channel roof to PCB substrate | 0.705 mm |
| Locking spine to PCB edge | 0.50 mm |
| Combined possible rigid guide play | 0.04 mm |

**These finished fits are not a claim of ordinary FDM accuracy.** Material, slot finishing, blade/roof/pin strength, guide deflection, repeated servicing and tolerance accumulation across six locking pins remain unqualified. The additional guide play can move the nominal key-stop bound to0.24 mm; this is not a permitted Panasonic overtravel rating. The existing copper/solder/switch study needs0.21 mm nominal motion to operate, but real tolerances and safe maximum travel still require measurements. A0.6→0.65→0.6 mm blade-depth change recomputed and restored all97 part signatures. The6.5 mm battery study still overlaps the rear by0.3 mm/1,350 mm³.

Six review-only component-height reservations are in `D:\popcalc-offload\phase27-guide-keepers\pcb-component-height-reservations.csv`. They cover deviceX5–5.8 and89.2–90 mm, Y±2 mm around the three stations, mapped to KiCad by X+50.3/Y+9.33 mm. Gross F.Cu-to-roof space is0.67 mm **before solder, air gap and tolerances**. Keep component bodies clear until the designer reviews this budget. These are not copper-routing prohibitions; no PCB keepout, placement, track, via or zone was created.

**Files and checks:** the current part set contains26 families. The four changed/new STEP files and all three v11 calculator native archives reopened in Fusion. Bidirectional native Boolean differences were empty for their compared solids, within Fusion modelling tolerance. An internal0.2 mm cube defect was deliberately introduced in a temporary keeper; the comparison rejected it despite unchanged outside bounds. A0.08013 mm³ front-shell volume-estimate difference was investigated rather than hidden: native Boolean comparison found no geometric difference. Raw failures and corrected verifier evidence remain on D:.

The full current dataset then passed **33 actual STEP reopens, two current calculator-native reopens plus the independent process-coupon native, and33 STL topology/bounds checks**. The separately offloaded v11 archive also passed its own native reopen. The existing six case-screw fit paths were rechecked read-only and rebound to the current review archive. The final native audit checked49 key/opening/guide centres and the preserved PCB; nominal declared-scope interference remains empty. The earlier49-pose camera sweep is v10 evidence; no new full camera sweep or physical qualification is claimed in this increment.

Current native/part files use their established Phase26/Phase27 paths. New offloaded evidence includes `construction.json`, `service.json`, `dimensions.json`, `exports.json`, `reopen.json`, `mesh.json`, `publication.json` and the placement CSV. `reports/current-exports.json` now identifies v11 and26 families. The previous complete v10 manifest/files were preserved before publication. The815-artifact release package remains an earlier checkpoint and has not been presented as a fresh v11/full-firmware release.

Actual native inspection views (transparent, cropped solids; not separate product designs):

![Installed keeper and locking pin — native inspection cutaway](../hardware/mechanical/fusion360/Phase27Prototype/views/archived/phase27-guide-keepers/keeper-installed-native-cutaway.png)

![Keeper released inward with rear and PCB omitted](../hardware/mechanical/fusion360/Phase27Prototype/views/archived/phase27-guide-keepers/keeper-released-native-cutaway.png)

Safe verification on the saved current model:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_current.py --read-only
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/validate_current_fit.py --read-only
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/reopen_exports.py
python hardware/tools/phase27_validate_meshes.py
```

Reopens run sequentially; complete native imports temporarily close only the saved calculator and reopen its exact cloud file to control laptop memory. `add_guide_keepers.py` is one-shot from the preserved v10 state; do not rerun it on v11. `phase27_publish_keeper_exports.py` is likewise a guarded v10→v11 publication. The full export helper was adapted to recognise v11; this increment actually generated the deltas using `export_guide_keeper_parts.py`, then published and verified the complete current set. Firmware remains parked and all production KiCad files remain unchanged.

## Latest guide-retention and actual PCB-copper study

The existing calculator remains **pop!calc v10**, saved and unmodified. A fresh native health check found zero warnings/errors:1,506 healthy timeline items,19 intentionally suppressed items and one unknown-state timeline group. Suppressed tools and the group were not incorrectly counted as failed geometry.

**PCB datum:** KiCad10.0.5 exported the actual unchanged four-layer source twice: substrate-only and normal-thickness pad copper (`--include-pads --no-extra-pad-thickness --no-components`). Both STEP files were reopened in Fusion; the substrate matches the saved reference to numerical precision. Its1.51 mm substrate-only depth omits the outer copper. Every one of the196 switch-pad rectangles was matched to the native export, including F.Cu assignment, thickness and exact XY. Under the existing saved transform, copper is atZ5.01 mm, not the substrate faceZ5.045 mm. The existing0.65 mm switch and0.05 mm solder studies imply an unpressed contact at4.31 mm and a0.06 mm nominal gap to the4.25 mm stem. This **supersedes the conditional0.045 mm substrate-only error warning** below. The remaining0.01 mm nominal-face difference is not a reason to change stems without real stack/tolerance measurements. Forty-four XY mismatches remain.

Evidence: `D:\popcalc-offload\phase27-pcb-mechanical-datum\report.json`, `switch-pads-native.json` and `switch-copper-validation.json`. `hardware/tools/phase27_pcb_datum.py` checks all196 pads; its eight tests reject wrong-side, moved, rotated, missing and duplicated copper evidence. No PCB save/synchronization, placement or copper editing occurs.

**Guide fastening:** the four existing1.2 mm locating pegs are not retaining fasteners. New local joint specimens were actually constructed in Fusion from the current front-skin/guide dimensions, without editing the product. The unapproved [NBK SNZ-M1.2-2-TZB candidate](https://static.nbk1560.com/images/en/product/miniaturescrew/SNZ-TZB/SNZ-TZB_1.pdf) has nominal2 mm length,1.8 mm head diameter and0.5 mm head height. Supplier dimensional tolerances and physical fit are not established. No price/stock or purchase claim is made.

The specimens have0.85/0.95/1.05 mm blind pilots, the unchanged1 mm skin,0.7 mm support height,0.8 mm guide,1.4 mm clearance bore and a proposed0.7 mm raised seat collar. Bearing seatZ3.8 leaves0.5 mm nominal major-thread overlap, before tip/chamfer/tap lead losses. An explicitly assumed+0.1 mm length screen leaves0.1 mm pilot-floor margin; an assumed+0.15 mm head screen leaves0.595 mm to the substrate face. These are study bounds, **not supplier tolerances or proven thread engagement**. The joint is not ready to adopt. In particular, supplier0.05 N·m is not a qualified torque for the proposed printed boss.

Actual outputs are on the SD card at `D:\popcalc-offload\phase27-guide-retention\`: editable19-parameter/78-entry native archive, six STEP/six STL files, a six-part screenshot, native/STEP reopen evidence and mesh checks. A0.1 mm collar-parameter change was measured and restored after reopening. The three blind holes were checked against the actual solid to confirm retained skin. The initial fixture layout and ambiguous assembly-bound labels were preserved separately; the final creation-time placements and separate component/assembly coordinates are checked explicitly. Main calculator dimensions, keys, PCB, battery and camera geometry are unchanged.

Before using a guide joint, measure the actual process bores, establish a usable thread-forming/tapping method and supplier tolerances, then test pull-out, hard-stop loads and repeated servicing. The small square coupons test the local boss only; they do not qualify the perforated full guide plate or its load distribution. No physical test has occurred.

Reproduction (run from the repository, with the existing saved calculator active):

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/validate_guide_retention_coupons.py
python hardware/tools/phase27_pcb_datum.py
python hardware/tools/phase27_pcb_datum_test.py
python hardware/tools/phase27_electrical_audit.py --current
```

`audit_current_pcb_datum.py` reopens the two source STEP exports in Fusion. To regenerate them, use `kicad-cli pcb export step --board-only` for the substrate and `--no-components --include-pads --no-extra-pad-thickness` for copper, with distinct output filenames as recorded in the SD provenance. `build_guide_retention_coupons.py` deliberately refuses to overwrite an existing native specimen; preserve the complete prior directory before a rebuild. Its source is retained in the existing Phase27 scripts folder. The supplier PDF opened through web tools; the independent local download returned HTTP403, so no local PDF checksum is claimed.

## Current saved assembly — 24 October 2026

The existing cloud document is now **pop!calc v10**, with **195 parameters and1,526 timeline entries**. The canonical `Phase26Prototype/native/popcalc_phase26_prototype.f3d` and current `Phase27Prototype/native/popcalc_phase27_review.f3d` were exported from that saved document and actually reopened in Fusion, alongside the native fit-coupon archive. All **31 STEP exports** reopened with their asserted dimensions; all **31 millimetre STL meshes** passed the topology/bounds checks. Earlier v4/191-parameter evidence below is historical.

The fastener correction lowers the bearing seat to12.35 mm, extends the pilot to1.8 mm/depth5.3 mm and opens the rear passage to2.3 mm. The rear support-web height follows the revised seat. Six maximum-sized screw envelopes have **0.23 mm nominal head margin and0.26 mm tip-floor margin**. Current read-only validation measures the six passages and checks all screw paths, excluding intentional front-pilot engagement; it also compares the89 other included physical parts against the preserved baseline. [The fastener note](phase27-case-fastener.md) retains the unresolved thread/process/strength/driver questions.

Existing USB work reserves the connector at X74.5 mm and modifies the rear opening; this is a CAD reservation, not a PCB placement or physical plug test. The approved180×95×14 mm outer bounds,49 key/opening/guide centres and imported PCB geometry remain preserved. The current49-position sweep (0–12 mm,0.25 mm steps) passed the stated nominal physical scope. Minimum F1/frame, fixed-clamp/rear and moving-clamp/rear distances remain0.30,4.90 and0.90 mm. The separate6.5 mm battery study still has its0.3 mm/1,350 mm³ overlap. No tolerance, fatigue or real assembly qualification is implied.

**F1/camera CAD status clarified — 26 October 2026:** The older “F1 interference” issue is not reproduced in the current saved v12 geometry. `reports/final-native-audit.json` includes the 3.1 mm maximum-body F1 envelope and all nominal physical occurrences, and Fusion reports zero positive-volume interferences at the retracted state. The current 49-pose v12 camera sweep also reports zero exact-solid interferences from 0–12 mm at 0.25 mm steps. The minimum F1-to-support-frame distance recorded by the prior motion checker is 0.30 mm; the motor remains a generic unselected envelope. This resolves only the current CAD-proxy clash, not clearance to a selected motor, manufacturing tolerance, assembly or physical movement.

Current evidence: `reports/final-native-audit.json`, `case-fastener-fit.json`, `repaired-motion.json`, `current-exports.json`, `reopen-validation.json` and `mesh-validation.json`. The fit report binds the current native archive by SHA-256; `case-fastener-fit-initial.json` preserves the earlier1,517-entry study. `validate_current_fit.py --read-only` rechecks the saved current assembly without changing it. Recoverable incoming geometry remains on `D:\popcalc-offload\phase27-fastener-fit\` and in the existing cloud version history.

## Earlier camera print-geometry milestone

**CAD development / fit-study outputs. Not manufacturing released.** Geometry is created, edited, exported and reopened in Autodesk Fusion. The existing calculator was not rebuilt in another CAD system. The recoverable incoming archive is `hardware/mechanical/fusion360/Phase27Prototype/baseline/popcalc_before_phase27.f3d`; the prior cloud version remains available.

## Actual defects corrected

Exporting the current camera parts exposed failures that a simple interference-free assembly did not detect. The STL audit found two four-use edges in the camera support frame and one in each flex-clamp base. These were real zero-ligament tangencies, not ignored tessellation warnings.

| Feature | Before | Native correction | Resulting nominal material |
|---|---|---|---|
| Two frame ears | 1.4mm holes at X91.8 tangent to ear edge X92.5 | Extend each ear outward by 0.5mm, using `camera_mount_ear_extension` | 0.5mm between bore and outside edge |
| Fixed/moving clamp base | 1.5mm bore tangent to unchanged cable-channel side | Extend outside edges by 0.6mm and shift paired base/cap screw centres outward by 0.3mm | 0.30mm to channel; 0.55mm to outer edge |
| Matching clamp caps | Existing matching holes | Widen and shift with their bases | Paired bores remain aligned |

The other two new controls are `camera_clamp_outer_extension` and `camera_clamp_screw_shift`. The original cable-channel width, clamp Z positions, 12mm stroke, lead-screw mechanism, enclosure, key centres, display, PCB and all other physical parts are preserved. New part strength, screw size, clamp lining/force, print process and thermal tolerance remain unqualified. A closed mesh does not establish a working cable strain relief.

The same native feature history is retained: **191 parameters and 1,517 timeline entries**, with the 20 camera assembly joints and motion link inherited. The change edits five existing components rather than importing a single replacement solid. Phase24B's standalone camera source is not overwritten.

## Checks actually executed

- Read the saved incoming v3 model: all 49 keys, circular openings and keyed bores match; no native feature warnings/errors. Imported PCB substrate remains Z5.045–6.555mm. Exact electrical switch-seat datum remains unresolved.
- Compared all other physical part bounds and volumes against the incoming assembly after the five-component repair; unchanged. No KiCad geometry or electrical part was edited.
- Swept camera deployment at **49 positions, 0–12mm in 0.25mm steps**, including the moving flex study. Actual camera-head positions were asserted. No positive-volume interference in the stated physical scope; own cable/clearance-envelope intersections are intentional. Candidate and overlapping pack studies are separately excluded, not claimed clear.
- Measured minimum frame-to-F1 distance **0.30mm**, fixed clamp-to-rear **4.90mm** and moving clamp-to-rear **0.90mm**. These are nominal rigid CAD clearances, not tolerance or fatigue margins. F1's actual assembled-height distribution and the raised bridge's strength remain open.
- Restored camera/button to zero, restored rear visibility and recomputed the native design. Saved into the existing cloud **pop!calc v4**. Final saved/reopened checks and hash-bound export results are recorded under `Phase27Prototype/reports/`.
- Exported **24 current custom-part families** as STEP and millimetre STL. The old Phase26 exports are historical. Each source model is retained editable, and STEP/STL files remain labelled `FIT-STUDY`.

No real motor, camera head, cable, spring, battery or printer was exercised.

## Useful home-process specimens

`native/popcalc_phase27_fit_coupons.f3d` is a separate small native fixture design, not a replacement enclosure. Fourteen editable parameters drive seven specimens:

1. Five 8×8×1mm keyed-guide plates with one through five small identification bores. Their width/height are 1.6×2.2, 1.7×2.3, 1.8×2.4, 1.9×2.5 and 2.0×2.6mm, each with a 0.2mm internal corner radius. The centre specimen reproduces the current guide's nominal opening; the specimen thickness is intentionally 1mm rather than the product guide's 0.8mm.
2. One circular-hole ladder: nominal 9mm science cap with radial gaps of 0.10, 0.15, 0.20, 0.25 and 0.30mm from left to right in native +X. Holes are 9.2–9.6mm diameter. Test against the actual science-keycap specimen exported from the product.
3. One **inert** 50×90×6.2mm sizing dummy. It illustrates a procurement budget only. It is not a cell, protective shell, selected battery or qualified swelling allowance. Check with power removed; never use it to force or compress a LiPo.

The guide specimens are laid out separately in native assembly space; individual exports retain component-local geometry. A parameter-change test moved `coupon_delta` from 0.05 to 0.06mm, recomputed and measured changed volumes/opening expressions, then restored 0.05mm. Both the native coupon and calculator archives are reopened in Fusion, rather than validated only as ZIPs or scripts.

Record printer/material, orientation, layer settings, cure/finish and measured bores/stems. Determine sticking, return, rattle and wear with actual switch/cap parts. Identify test pieces by bore count and record each result. Do not select a fit just because an unmeasured part appears to slide. Thin frame/keeper/fork/closure features are not generic 0.4mm-nozzle FDM parts; use an appropriate qualified process or revise after actual coupons. No final material, thread torque or printable clearance is approved here.

## Open packaging limits

The **6.5mm finished-pack study still intersects the rear by 0.3mm / 1,350mm³**. No battery compression, PCB shift, wall thinning or exterior-depth change was adopted. With nominal PCB allocation ending at Z6.6 and rear inside Z13.2, gross space is 6.6mm; illustrative 0.2mm gaps each side leave 6.2mm before additional required pack allowances. A real finished protected/NTC/harness drawing and manufacturer expansion requirements are still needed.

The camera's nominal U-loop centre radius stays 2mm; assumed 0.1mm thickness gives 1.95mm inside radius. No exact repeated-flex MIPI assembly supports that geometry yet. Motor/screw/nut/thrust support, screw selections, clamp lining and raw-head dimensions remain unresolved. The existing 44 switch XY mismatches, conditional 0.045mm seating-datum error, guide fastening and side-button electrical/PCB-notch decisions remain explicit blockers. See the master plan for owner/supplier gates.

## Camera actuator candidate fit screen — 26 October 2026

Read-only inspection of the saved Fusion v12 confirms the current 6×12×6 mm generic motor reserve and the separate 6×15.15×6 mm provisional DM06202 motor/nose envelope. FAULHABER's manufacturer-listed motor-plus-linear-actuator example is 6×19.3 mm, making its overall length 4.15 mm greater than that provisional envelope. The product page example has a different winding code from the candidate; exact configuration and CAD are still required. No part was selected and no Fusion or electrical design was edited. See the [source-backed comparison and next gate](phase27-camera-actuator-fit.md).

## Reproduce safely

From the repository root with Fusion/MCP running:

```powershell
# Read-only incoming/current geometry audit; outputs are reports, no CAD edits.
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_current.py --read-only
# Export/reopen require the intended current clean native document.
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/export_current_parts.py
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/reopen_exports.py
python hardware/tools/phase27_validate_meshes.py
```

`repair_print_geometry.py` is **one-shot from the preserved 188-parameter v3 baseline only**; do not run it on the repaired model. `verify_repaired_motion.py` changes poses and restores zero; it does not qualify a dynamic cable. `build_fit_coupons.py` creates only the small native fixture document, exports it and closes it, retaining the calculator. `present_repaired.py` temporarily changes poses/visibility for actual Fusion captures and restores the closed state. The runner records raw successes/failures. Initial malformed-expression/name/scratch-document issues in coupon construction were corrected; failed runs are retained. Initial three-part mesh failures are preserved separately from final passing validation.

See `reports/mesh-validation.json`, `reopen-validation.json`, `print-geometry-repair.json`, `repaired-motion.json` and `final-native-audit.json` for final evidence and source hashes. The development-package manifest binds the copied actual files to those checks. The archive, exports and screenshots support a review and fit-test programme; they do not release a complete mechanical assembly for fabrication.
## Native battery packaging trials — 25 October 2026

The current saved Fusion v12 was inspected with **temporary native BRep solids**, preserving the live assembly. Six cases were checked against103 current nonlegend bodies. No occurrence, parameter, board position, wall or battery size was changed in the saved design.

| Trial | Native result | Meaning |
|---|---|---|
| Current50×90×6.5mm study, Z7 | Rear intersection1350mm³,0.3mm axial overlap | Existing conflict confirmed |
| Same study balanced at Z6.65 | No rigid overlap;0.05mm nominal board/rear gaps | Nominal clearance only; not a toleranced solution |
| Same study at Z6.8 |0.2mm board gap; rear intersection450mm³/0.1mm | One-sided clearance does not solve packaging |
| Inert50×90×6.2mm budget at Z6.8 | No modeled intersection;0.2mm board/rear gaps | Procurement sizing limit only, not selected pack |
| Rotated90×50×6.5mm, X2.5/Y110/Z6.65 | Front2.53894mm³; rear66.46431mm³; both old retainers228.4mm³ each | Rotating the pack needs additional structural changes and does not increase depth |
| Board-group forward0.3mm,6.5mm battery atZ6.5 | Battery clears, but substrate/LCD overlap828.036mm³ and front/support overlap1.8mm³ | Reject a simple uniform PCB shift as a fix |

Actual substrate rear isZ6.555 and frontZ5.045; it excludes copper and is not the full nominal1.6mm board. The separate conservative full-board reservation usesZ5..6.6. LCD maximum rigid rear isZ4.95, leaving0.095mm substrate gap but only0.05mm nominal full-stack gap. A forward0.3mm full-stack reservation intersects LCD1009.8mm³. The0.05mm forward limit is **zero-gap geometry**, not a usable assembly allowance.

The balanced6.5mm case is deliberately retained as a counterexample to “no interference means fit.” The6.2mm case likewise does not establish battery safety: the actual finished protected pack, NTC, insulation, wires, dimensional variation and manufacturer expansion limits remain unqualified. Current bodies do not include every eventual PCB component or a qualified flexible harness. No battery compression or weakening of the shell was adopted.

Reproduce in the existing clean v12 document:

```text
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_battery_packaging.py --read-only
```

Full per-body intersections/distances, parameter expressions, source inventory and unchanged PCB/native hashes: `D:/popcalc-offload/phase27-battery-packaging/native-report.json`. All217 expressions and103 persistent-body signatures matched before/after, with1706 timeline entries and no unsaved source changes. Initial copied-body/source-volume signature mismatch was corrected by comparing the persistent source directly before/after; the failure receipt remains available. Final six-case native assertions passed. No physical qualification, PCB move or native geometry update is claimed.


## USB port centering study — 26 October 2026, 02:30 UTC

Re-ran `scripts/audit_centered_usb.py` through the read-only Fusion MCP runner on saved `pop!calc v12`. The script copied the modeled USB body/plug reservations into transient BReps and tested three positions against 103 current physical bodies. It confirmed the native source parameters, body inventory and PCB hash were unchanged; Fusion document remained unmodified. Machine results: `D:/popcalc-offload/phase27-quilter-sync/centered-usb-native.json`.

At the current position the rectangular plug/cable reservation overlaps the shell by 7.694 and 1.482 mm³ and the PCB substrate envelope by 3.237 mm³. Shifting the port 27 mm to the device center while keeping the other package fixed adds a 19.382 mm³ collision with the current battery-side retention, plus 45.572 mm³ at the rear shell (front shell and PCB overlaps remain). An additional 1.4 mm outward shift still overlaps shell and PCB envelopes. These modeled intersections show that moving J1 alone cannot center the port within the current package; it requires coordinated port-opening, PCB-edge, shell and battery-retention geometry review. No enclosure opening or connector move was made.

The trial uses rectangular USB body/plug reservations rather than manufacturer-exact solids; it omits solder lands, connector stakes, cable variation and unmodeled electronics. Therefore these are packaging warnings for redesign, not proof that an exact connector cannot fit. The battery pack is unselected and the report explicitly does not approve a port position or claim physical clearance. Re-run with the saved clean v12 document using `python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_centered_usb.py --read-only`.

## Current native assembly verification — 26 October 2026, 03:36 UTC

Re-ran the read-only Fusion audit on saved `pop!calc v12` (Fusion 2705.1.30). It remains version 12 with 217 parameters and 1706 timeline entries; feature errors and selected physical-body interferences are zero, and the external box remains 95 × 180 × 14 mm. All 49 key centers still match the current native openings and guide geometry. The separate 50 × 90 × 6.5 mm battery study remains explicitly unqualified and intersects the rear shell by 0.3 mm (1350 mm³). This does not resolve the battery packaging blocker. Reports refreshed: `hardware/mechanical/fusion360/Phase27Prototype/reports/final-native-audit.json` and `hardware/validation/phase27/keyboard-native-current.json`. The Fusion document remained saved and unmodified; no geometry or PCB data changed.

## Native Fusion v12 re-audit — 26 October 2026, 05:45 UTC

Re-ran the existing native audit directly in the open Fusion document `pop!calc v12`. Fusion confirms version 12, 217 user parameters, 1,706 timeline entries and zero feature errors. The external envelope remains 95 × 180 × 14 mm. All 49 native keycap centers match their case openings and keyed guide bores. The selected physical-solid set has zero modeled interferences. The separate unqualified 50 × 90 × 6.5 mm battery study still intersects the rear shell by 0.3 mm / 1,350 mm³; it was excluded from the selected physical set and is not resolved. The saved design stayed unmodified; the audit refreshed `hardware/mechanical/fusion360/Phase27Prototype/reports/final-native-audit.json` and `hardware/validation/phase27/keyboard-native-current.json`. These are CAD checks, not manufactured-fit or battery-compression evidence.
