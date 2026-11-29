# Phase 27 — continuation of DeepSeek's endpoint schematic

26 October 2026. **DESIGN IN PROGRESS. Review draft, not a production merge.**

The owner's attached DeepSeek handover was checked against its actual generator,
temporary project, netlist and ERC output. Its 70 additional references exist in
a staged design; they were not present in the 199-reference production design.
The original stage and evidence were preserved on D: before corrections.

## Engineering files

The corrected, editable KiCad review project is:

`D:/popcalc-offload/deepseek-endpoint-review-20261026/final/work/stage-display-stepper/popcalc.kicad_pro`

Its root schematic is in the same directory. Open this project to inspect the
269-reference draft; do not mistake it for the canonical production project.
Both use the existing ten-sheet hierarchy. No new PCB or enclosure was created.

The production schematic, symbol library, project and PCB remain byte-identical
to their state at the start of this continuation. The PCB SHA256 remains
`ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e`.
No PCB synchronization, placement, routing, copper, layer or mechanical changes.
JP1 remains open; charging has not been enabled.

## Implemented corrections

- Added the draft's `+3V1_DISP` power symbol to its **local popcalc library** and
  changed the embedded/instance library IDs accordingly. The power pin retains
  the exact same net name. The previous nonexistent stock power symbol is gone.
- Removed the empty storage I2C hierarchy branches and the unnecessary root RF
  port in the review copy, including both ends of each hierarchy interface and
  their label-only stubs. No ERC exclusions or severity reductions were added.
  RF matching connections remain on the processor sheet. Its net changes name
  from `/RF_ANT_50R` to `/Processor/RF_ANT_50R`; its physical pin group is identical.
- Fixed horizontal two-terminal symbol field orientation and separated review
  annotations/components. Exported native SVGs expose real readability problems
  that ERC alone cannot find. These are schematic drawing changes only.
- Corrected a pre-existing reader bug: KiCad netlists use `comp`, not `component`.
  The old semantic comparison could silently compare two empty inventories.
  Empty inventories now fail; regression tests cover this failure and the
  production merge gate. The actual 269-component inventory was rechecked.
- Added a bounded, file-modification-aware standard-symbol library cache to
  avoid repeatedly parsing the same large libraries while rebuilding the draft.
  Selected symbols remain deep copies.
- Made the generator **review-only by default**; `--promote` fails explicitly
  while the known interface/part conditions below remain unresolved. Default
  execution cannot silently adopt inferred pinouts into production.
- Added read-only production hash checks, native footprint/pad verification,
  expanded ERC and fresh-output validation. Bulky artifacts remain on D:.

## Actual verification

KiCad 10.0.5:

| Check | Result |
|---|---|
| Production default ERC | 0 errors / 150 `isolated_pin_label` warnings |
| Corrected review default ERC | 0 errors / 0 warnings |
| Corrected review expanded ERC | 0 errors / 0 warnings |
| Review census | 269 refs: 199 retained, 70 added, none removed |
| Native footprint loading / pad mapping | 269 checked; no missing footprints or required pads |
| Existing non-reserved pin connectivity | 532 memberships preserved; eight former NC module pads explicitly excluded |
| Draft before/after electrical connectivity | All physical pin groups preserved; RF net-name change noted above |
| NC pseudo-nets | 32; these are explicit NCs, not a claim of full subsystem qualification |
| Tool regression tests | 3 passed |

Expanded ERC re-enables `single_global_label`, `four_way_junction`,
`simulation_model_issue` and `footprint_filter` as warnings in the **review copy**,
then restores the project bytes. Production settings are not edited.

Default ERC's success does not prove the electrical assumptions below. Native
pad mapping proves that schematic terminals exist on the nominated lands; it
does not prove the actual selected part or mating cable is correct.
PCB DRC, firmware builds and physical tests were not rerun: those sources were
unchanged, and this is an isolated schematic review. Prior production DRC findings
remain open; see the manual-layout handoff rather than treating this as PCB release.

## Conditions preventing production integration

| Draft area | Exact unresolved condition |
|---|---|
| Camera J55 | The draft itself states its 15-pin Pi-style mapping is inferred. Selected Seeed 114992267 is a replacement sensor head; the actual head/adapter connector, rails and pinout need part-specific evidence. Do not adopt FH12-15S or its contact assignments on this basis. |
| Display J50 | HOTHMI V3-0 mating contact face/order, tail tolerance compatibility and non-touch contacts 1–5 still need confirmation. Marking these NC does not resolve that uncertainty. |
| Display power U7 | MIC5504-3.1YMT remains a candidate. Panel current, input headroom/dropout, rail tolerance and reset/power-down signal backfeed must be established. A 3.1 V label alone is not supply qualification. |
| Backlight U9/L50/D51/R53 | TPS61165/passive candidates still require worst-case current, start-up/open-LED voltage, effective capacitance and power/height review. The panel's nominal LED current is not a verified maximum. |
| Motor U8/U10/U11/J51/J52 | Actual motor, force/current/hold limits, endpoint sensor/cable and independent safety-permit policy remain undefined. The OE pulldown/capacitor is not independent end-stop or reset safety. |
| Side button/exam endpoints | J53/J58 and their input networks are candidate interfaces, not physically qualified or trusted exam controls. |
| RF matching J59/R86/C48/C49 | Antenna/matching and mechanical location remain a study; a 0-ohm/DNP network is not RF qualification. |
| Battery/charger | Exact protected pack, NTC and operating load remain unqualified; retain JP1 open. |

The existing component/interface review documents remain authoritative, including
`hardware/validation/phase27-integration/display-stepper-netplan.md` and its safety
clarification, `hardware/docs/display-qualification.md`, and the isolated motor,
display and backlight proposals. This continuation does not approve new parts.

## Reproduction and next step

From the repository root in PowerShell, use a fresh D: work/output path:

```powershell
$env:POP_CALC_ENDPOINT_WORK = 'D:/popcalc-offload/endpoint-next/work'
$env:POP_CALC_ENDPOINT_EVIDENCE = 'D:/popcalc-offload/endpoint-next/evidence'
python hardware/tools/phase27_complete_endpoints.py --stage-only
python hardware/tools/validate_endpoint_review.py --stage D:/popcalc-offload/endpoint-next/work/stage-display-stepper --output D:/popcalc-offload/endpoint-next/checks
python hardware/tools/test_endpoint_review.py
```

The validation output directory must not already exist. Full source hashes,
commands, netlists and native terminal audits are on D: under the current
`final/evidence` and `final/checks-latest`; rendered review sheets are in `final/svg`.
Original DeepSeek sources/evidence are in `before`. Intermediate experiments
are retained as such and are **not** the final validation result.

Resume with the exact camera head/host-adapter interface evidence and the
display supply/mating conditions above. Integrate verified subsystems separately
after their actual part/pin assumptions are resolved; do not bulk-promote all 70
references because their draft now passes ERC. The production schematic remains
functionally incomplete.
