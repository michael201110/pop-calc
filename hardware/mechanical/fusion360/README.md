# Fusion assemblies and fit validation

The current handheld is **pop!calc V7 - Complete Parametric Calculator**, version 4 in Admin Project. Its standalone F3D and full STEP include the native enclosure, keypad, display, camera, speaker, battery harness, and thin PCB with front-side placement. [V7 archives and manifest](V7/README.md)

To repeat the interference check, open the complete V7 design and run the validation script in Fusion's Python environment. It resolves each reported body to a top-level subassembly and records cross-subassembly hits separately. It also measures the wake pill. Run the repository release checker to verify that the saved proof, archives and PCB revision agree. [Fusion validation script](validate_assembly.py) · [Latest results](../../validation/single-sided-20261129/README.md)

## Archived modelling workflows

Fusion access is now working through the local MCP. Phase24 created and reopened a genuine parametric camera-lift archive: `Phase24Camera/native/popcalc_phase24_camera_review.f3d`. See `Phase24Camera/README.md` and `docs/phase24-handover.md` for native validation, motion views and unresolved packaging assumptions. This is a camera mechanism concept, not a completed native enclosure.

The paragraphs below describe the earlier frozen enclosure/import workflow; Phase24 uses a freshly exported current substrate and its own documented alignment. Enclosure modelling remains authorised inside Fusion only.

The Phase24 PCB-only sources were `../../rev1/step/popcalc-unified-board-{kicad,local}.step`. `../../rev1/board-contract.json` records one board and deliberately leaves shared device Z unqualified. The local STEP uses X right/Y down and board-local Z. It does not establish an enclosure fit.

Add `ImportUnifiedPCB` through Fusion Utilities → Scripts and Add-Ins to import the hash-checked current board in a NEW design. This script has only been syntax-checked, not executed in Fusion. Establish shared Z and reconcile the component, key, display, battery and connector stacks before adapting native enclosure features.

`PopcalcFusion` is the historical split-board enclosure constructor and refuses the new single-board contract. Existing external enclosure builders and their40 older STEP exports are frozen historical artefacts. Do not run `build_mechanical.py`, `../cad/model.py` or `export_integration.py` as the current workflow. No enclosure was generated outside Fusion during consolidation.

The earlier handover (archive reference `../../../docs/phases17-18-handover.md`).

## Phase24B refinement

The existing camera assembly now has a removable keeper/cap, constrained rectangles, commercial motor-envelope studies and61 sampled flex-clearance bodies. See `Phase24Camera/phase24b/README.md` and `docs/phase24b-handover.md`. Battery clearance and final part qualification remain blocked.
