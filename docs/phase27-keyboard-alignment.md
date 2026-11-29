# Phase 27 keyboard alignment and prototype gate

## Current v12 vertical stack gate — 25 October

**Actuation tolerance closure fails the present catalogue-based screen; no product geometry was changed.** The44 XY moves were applied26October; this separate Z/actuation issue remains open. The native audit tested all49 actual key solids against the guide at0.199/0.201mm and, with the guide lifted0.04mm,0.239/0.241mm. All196 exact-solid probes bracket the expected rigid stops. It does not model guide/roof deflection or load capacity.

The current native stem ends atZ4.25mm. The earlier actual KiCad copper/pad audit, bound by its report hash and unchanged PCB bytes, puts the F.Cu switch-pad surface atZ5.01mm. With the existing **assumed0.05mm solder stand-off**, nominal0.65mm switch height gives a0.06mm rest gap, rather than the0.05mm predicted from the old Z5.00 parameter alone. No seating datum was silently moved.

The [Panasonic July2025 catalogue](https://mediap.industry.panasonic.eu/assets/imported/industrial.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_3026s.pdf), printed page3, shows EVP0AFB65 height0.65mm and general dimension tolerance±0.1mm. The separate+0.15/-0.1 annotation belongs to the **0.3mm terminal width**, not the height. The source drawing was downloaded, rendered and visually inspected. Its nominal0.15mm stroke is **not** a guaranteed closure stroke or allowable compression/overtravel. Detailed current supplier specifications remain necessary; this is a catalogue-limit screen, not a claim about a measured batch.

| Height used in screen | Rest gap, fixed assumed solder | Imposed compression at0.20mm stop | Imposed compression at0.24mm stop |
| --- | ---: | ---: | ---: |
| 0.55mm | 0.16mm | 0.04mm | 0.08mm |
| 0.65mm | 0.06mm | 0.14mm | 0.18mm |
| 0.75mm | **-0.04mm preload interference** | 0.24mm | 0.28mm |

These are geometric demands on a switch, not proven mechanical travel or safe deformation. Even using nominal stroke as an optimistic actuation screen, the shortest-height case cannot reach it before the stop. At the high-height end there is potential preload before pressing. Height spread0.20mm plus nominal stroke0.15mm already needs a0.35mm motion budget to accommodate both no-preload and closure through a rigid stack, **before other tolerances**; that is a necessary screen, not a recommendation to increase key travel. The permitted compression, actual switching threshold, solder distribution, force/deflection and thermal effects are not established. Merely lengthening the stems or loosening the keeper slots cannot close these requirements safely.

### Actual native single-key test parts

`D:/popcalc-offload/phase27-v12-key-stack/single-key-source-stack.f3d` contains exact source-matched SW10 key geometry and12×11mm crops of the real front shell and0.8mm guide. Its **two position parameters/eight timeline entries** control `key_press` and `guide_lift`; source shapes are expressly native base-feature snapshots, not regenerated full product key history. The existing calculator retains its original parametric source. No switch, PCB or new component was added.

The native file was actually reopened; both position parameters were exercised, all four clear/blocked stop cases passed, and zero pose was restored exactly. All three STEP exports were reopened and compared by empty bidirectional Boolean differences. Three STL meshes passed closed-edge/orientation/bounds checks. The inspection image was visually reviewed. The local pieces omit full-case stiffness and positive retention and are **not a self-supporting assembled rig**.

![Source-matched SW10 key, transparent front and guide inspection](D:/popcalc-offload/phase27-v12-key-stack/single-key-native-inspection.png)

For a later bench fixture, secure the front/guide crops using independent measured tooling, preserving their source relative Z positions. Establish actual PCB copper, mounted switch top and stem-tip datums using dimensional metrology. First inspect unpowered fit and rest clearance without pressing the real switch. Obtain supplier closure-travel, maximum compression/force and height limits before applying a controlled press with measured force/displacement and a mechanical stop. Record the real actuation/release points with continuity measurement. Test both families and multiple mounted specimens; a single SW10 coupon does not qualify all49 keys. The intentionally colliding CAD poses are fault tests, not physical test commands. Do not load an unsupported0.8mm guide coupon or infer full-case strength from it.

Reproduction from the repository with saved clean pop!calc v12 active:

```powershell
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/audit_keyboard_stop_stack.py --read-only
python hardware/tools/phase27_key_stack.py --meshes
python hardware/tools/run_phase27_fusion.py hardware/mechanical/fusion360/Phase27Prototype/scripts/verify_single_key_stack_fixture.py
python hardware/tools/phase27_verify_j1.py
```

`build_single_key_stack_fixture.py` is guarded initial construction and refuses to overwrite its native output. `native-stack.json`, `interval-screen.json`, `fixture.json`, `fixture-verification.json`, `fixture-mesh.json`, the manufacturer PDF/drawing and exports remain on the SD card. Native source hashes are recorded; the original calculator stays saved/unmodified v12. Initial audit failures exposed the key wrapper hierarchy and were corrected to select the actual key-body occurrence; all196 final probes executed. No firmware change, charging enable, PCB edit, part substitution or physical test occurred.

**26October update:** all44 outstanding XY moves are applied to the canonicalPCB, and all49 keys are locked at the current native Fusion centres. Their openings/guides also match. See [current handoff](manual-layout-handoff.md). This does not qualify the Z stack or physical keyboard; the original proposal/reproduction notes below are historical.

## Verified geometry

The initial Fusion read of existing `pop!calc v3` and the final reopened v4 check preserve the same key geometry; current evidence is saved as `hardware/validation/phase27/keyboard-native-current.json`. All 49 key centres, all 49 circular front openings and all 49 keyed guide bores agree with `hardware/mechanical/keypad-spacing-review/key-coordinates-proposed.csv`; maximum centre difference is below 0.000001 mm. The guide sketch reports fully constrained.

| Item | Current native geometry |
| --- | --- |
| Science/navigation row centres, mechanical Y | 71.02, 82.52, 94.02, 105.52, 117.02 mm |
| Numeric row centres, mechanical Y | 130.02, 143.02, 156.02, 169.02 mm |
| Pitch | 11.5 mm science/navigation; 13 mm numeric |
| Round cap diameters | 9 mm science/navigation; 11 mm numeric |
| Front openings | 9.3 / 11.3 mm; provisional 0.15 mm radial clearance |
| Retaining flanges | 10 / 12 mm diameter; provisional geometry |
| Guide bores | 1.8 × 2.4 mm, 0.2 mm internal corner radius |
| Stem | 2 mm original diameter, 1.4 mm across flats |
| Guide fit | Nominal 0.2 mm clearance per side across flats and along full stem diameter |
| Closest nominal cap-edge gap / opening web / flange gap | 2.0 / 1.7 / 1.0 mm |
| Lowest visible cap edge | Mechanical Y174.52 mm, 5.48 mm from the body end |

These are nominal CAD dimensions, not printer/material allowances or proven structural margins. No physical key feel, wear or actuation test has occurred.

## Exact PCB move proposal

`hardware/validation/phase27/keyboard-move-proposal.csv` and `keyboard-alignment.json` list every SW1–SW49 with diode identity, electrical matrix row/column, actual pad nets, original and target KiCad coordinates, deltas, footprint, copper side and preserved rotation. Every switch/diode pair was checked against the actual PCB nets. The 49 identities still occupy the original 7 × 7 electrical matrix exactly once.

The existing coordinate transform is:

`KiCad X = mechanical X + 50.3 mm; KiCad Y = mechanical Y + 9.33 mm`.

This is independently reproduced by the actual four-edge board outline (KiCad X55.3…140.3, Y23.33…186.83) and current Fusion PCB reference bounds (X5…90, Y14…177.5), plus SW1's original datum: mechanical (12.5,71.02) → KiCad (62.8,80.35). Both XY axes retain their existing directions; do not mirror or rotate the layout.

All proposed X deltas are zero. SW1, SW2, SW3, SW6 and SW26 already align. The other switches move downward by 1…7 mm: 6 move 1 mm, 6 move 2 mm, 6 move 3 mm, 11 move 4 mm, and 5 each move 5, 6 and 7 mm. For example, SW4 becomes (62.8,91.85) and SW49 becomes (131.8,178.35). No diode placement proposal is implied; diode grouping and later routing remain the owner's layout work.

The actual board remains unchanged, four-layer and unrouted: zero track segments, vias and zones. Existing pad geometry, nets, rotations, outline and all non-switch placements are preserved.

## Host/software correction

`firmware/keymap.json` now follows the verified expanded mechanical coordinates, including its top-left and centre fields. The recoverable original is `hardware/validation/phase27/keyboard-keymap-before.json`. All 49 identities, diode/matrix assignments, diameters and primary/SHIFT/ALPHA actions are unchanged. The generated keymap guide was refreshed through the existing generator.

`firmware/tools/component_files.py` now preserves the authoritative JSON map. It previously rebuilt positions from the legacy `hardware/docs/keyboard-mapping.csv`, silently undoing the expanded geometry. That older CSV remains an electrical identity reference; its mechanical centres are historical.

The host preview now maps a 95 × 114 mm key region (Y64…178) with one uniform scale. Its prior fixed 380 × 470 pixel box used different X/Y scales and compressed circular caps into ellipses. The actual browser measurement at 380-pixel content width is 4 pixels/mm in both axes, zero cap width/height difference, all 49 caps inside the region, and under 0.002 pixels maximum centre/diameter rounding error. Literal `(` keys now keep their visible labels instead of becoming blank. Clicking only simulated physical keys entered `2+3` and produced `5` through the existing native C++ runtime.

Evidence: `keyboard-preview-browser.json`, `keyboard-preview-browser-full.png` and the preview logs in `hardware/validation/phase27/`. This is host simulation, not keypad hardware testing. The preview was started at `http://127.0.0.1:8787/` using a copied executable so it does not lock the firmware build output.

## Actuation and manufacturing blockers

The existing stack uses nominal switch height 0.65 mm, assumed solder standoff 0.05 mm, stem end Z4.25 mm and total cap travel 0.20 mm. With `pcb_front_z=5.000 mm`, the resulting rest gap is 0.05 mm and nominal switch depression at the stop is 0.15 mm. The manufacturer's nominal stroke is not a maximum permissible overtravel specification.

**A further Z-datum discrepancy is exposed:** the imported PCB reference body begins at Z5.045 mm rather than the design parameter's Z5.000 mm. If that minimum-Z face is treated as the switch land/seating plane, the same solder/height assumptions give a 0.095 mm rest gap and only 0.105 mm depression at the 0.20 mm stop. This is a conditional sensitivity calculation; a body bounding box is not sufficient evidence to approve the actual copper/solder seating datum. Do not lengthen stems or move the stop solely to force a nominal result.

Before a complete keyboard is printed/assembled, resolve:

1. The exact board-face/copper/solder switch datum, board bow and assembled switch-height distribution.
2. Minimum required actuation stroke and permissible maximum depression, including full manufacturing tolerances and cap-stop compliance.
3. Positive fastening for the guide plate. Its locating pegs are not retaining screws; screw/process selection is still open.
4. Printed/finished stem and bore fit, tilt, rotational play, force/rebound and guide wear. Nominal interference-free CAD does not validate them.
5. Worst-case flange capture and front-opening clearances after the selected process and material are specified.

Start with a small science-key and numeric-key fit/actuation coupon using actual purchased switches and representative soldering. Measure resting preload, closure position, stop position and return across the coupon before committing to all 49. Existing Phase26 provisional STEP/STL exports predate later mechanism edits; they are not a current complete manufacturing release.

## Reproduction and safe manual placement acceptance

From the existing repository root:

```powershell
python hardware/tools/phase27_keyboard_alignment.py --browser-report hardware/validation/phase27/keyboard-preview-browser.json
python hardware/tools/phase27_keyboard_alignment_test.py
python firmware/tools/keymap.py --check
```

The first command writes review evidence only. The fault-injection suite passed 18 tests, including in-memory application of all proposed moves, wrong row/column nets, duplicate-pad disagreement, changed guide/opening geometry, changed outline, stale host geometry, rotation/non-key-placement preservation, generator regression, stretched browser scaling and missing browser keys. The known old placement is reconstructed in memory from the preserved pre-change keymap, so later approved manual placement does not invalidate this regression fixture. The in-memory move fixture is never saved as a PCB.

Historical pre-move release check (current board now passes with49/49 positions aligned):

```powershell
python hardware/tools/phase27_keyboard_alignment.py --assert-aligned --output-dir hardware/validation/phase27/keyboard-release-gate
```

For the owner's manual layout work:

1. Preserve the existing PCB and the current `keyboard-alignment.json` as the pre-edit baseline. Confirm no unreviewed schematic update is pending.
2. In KiCad, use the proposal's **absolute target coordinates** for SW1–SW49; retain every footprint, orientation, side and pad/net assignment. Leave the five already-aligned switches in place. Do not apply each delta twice.
3. Do not update the mechanical model to match old PCB centres. Review nearby diode/component clearances and retain the approved outline/layers. No routing or fills are authorized by this procedure.
4. Save manually, then run the gate with the original JSON baseline and a different output directory:

```powershell
python hardware/tools/phase27_keyboard_alignment.py --baseline hardware/validation/phase27/keyboard-alignment.json --assert-aligned --output-dir hardware/validation/phase27/keyboard-owner-review
```

Acceptance requires zero centre mismatches and a matching protected-content fingerprint. The fingerprint ignores only SW1–SW49 XY fields: rotation, electrical pads/nets, all non-key placements, outline, routing and board settings remain protected. Any additional intentional edits need their own review; do not bypass that failure. Run KiCad DRC after the actual manual edits and update the PCB STEP handoff/native Fusion PCB reference before claiming electrical–mechanical alignment. Finally close the separate Z-stack and physical coupon gates; zero XY mismatches alone does not establish a working key.
