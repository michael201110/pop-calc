# 8 November 2026 copy manifest

This is the record of the original workspace copy. See the [current hardware index](hardware/README.md) and [current handoff](docs/AI_HANDOFF.md) for the maintained project.

**Created:** 8 November 2026  
**Source:** `C:\Users\michael\Documents\GitHub\popcalc`  
**Destination:** `C:\Users\michael\Documents\GitHub\pop-calc`  
**Mode:** curated copy, no `.git` history, no build outputs, no validation archives.

## Why this copy exists

This is a clean continuation/handoff tree. It keeps the files needed to open, inspect, build, and continue the project:

- current KiCad schematic and PCB sources;
- all schematic sheets, local symbols, and footprints;
- firmware source, tests, tools, host preview, and embedded diagnostics;
- hardware/mechanical tooling and the current Fusion native model/exports;
- current BOM, component decisions, part-selection documents, and datasheets;
- the most recent status, block-closure, build, and handoff documents.

Historical candidates, generated evidence, build products, caches, and stale release packages were intentionally left behind.

## Included

### Root

- `.gitignore`
- `README.md` — new curated overview (the old stale README was not copied)
- `COPY_MANIFEST.md` — this file
- `SHA256SUMS.txt` — integrity manifest
- `docs/` — selected current documents
- `firmware/` — source, tests, tools, docs, diagnostics
- `hardware/` — KiCad, schematics, libraries, datasheets, tooling, BOM, mechanical
- `tools/` — repository-level packaging/inventory tools

### KiCad project

- `hardware/popcalc.kicad_pro`
- `hardware/popcalc.kicad_sch`
- `hardware/popcalc.kicad_pcb`
- `hardware/popcalc.kicad_dru`
- `hardware/fp-lib-table`
- `hardware/sym-lib-table`
- `hardware/schematics/` — all nine child sheets
- `hardware/libraries/` — local symbols and footprints

### Hardware documentation

Selected current documents:

- `component-selection.md`
- `battery-selection.md`
- `display-selection.md`
- `pin-allocation.md`
- `power-budget.md`
- `power-qualification.md`
- `design-decisions.md`
- `hardware-architecture.md`
- `pcb-architecture.md`
- `pcb-stackup.md`
- `validation.md`
- `mechanical-constraints.md`
- `module-qualification.md`
- `rev-a-bringup.md`
- `prototype-bom.csv`

### BOM and component decisions

- `hardware/rev1/README.md`
- `hardware/rev1/bom.csv` — current 230-row production BOM
- `hardware/rev1/component-decisions.csv`
- `hardware/rev1/architecture.json`
- `hardware/rev1/stackup.json`
- `hardware/rev1/connectivity.json`
- `hardware/rev1/footprint-pad-audit.csv`
- `hardware/rev1/placement-delta.json`
- `hardware/rev1/reference-reconciliation.csv`
- `hardware/rev1/prototype-cost.md`
- `hardware/rev1/manual-layout/`
- `hardware/rev1/proposals/` — all current review circuits
- `hardware/rev1/sources/`
- `hardware/rev1/step/`
- `hardware/rev1/flash-proposals/`

### Mechanical

- `hardware/mechanical/README.md`
- `hardware/mechanical/keypad-spacing-review/`
- `hardware/mechanical/fusion360/README.md`
- `hardware/mechanical/fusion360/build_mechanical.py`
- `hardware/mechanical/fusion360/component-manifest.json`
- `hardware/mechanical/fusion360/export_integration.py`
- `hardware/mechanical/fusion360/parameters.json`
- `hardware/mechanical/fusion360/validation.json`
- `hardware/mechanical/fusion360/Phase27Prototype/README.md`
- `hardware/mechanical/fusion360/Phase27Prototype/native/` — current `.f3d` archives
- `hardware/mechanical/fusion360/Phase27Prototype/exports/` — current STEP/STL/print-fit exports
- `hardware/mechanical/fusion360/Phase27Prototype/scripts/` — current Fusion scripts
- `hardware/mechanical/fusion360/Phase27Prototype/views/`
- `hardware/mechanical/fusion360/Phase27Prototype/reports/` — selected summaries:
  - `final-native-audit.json`
  - `case-fastener-fit.json`
  - `case-fastener-fit-recheck-20261026.json`
  - `current-exports.json`
  - `mesh-validation.json`
  - `reopen-validation.json`
  - `reopen-progress.json`
  - `repaired-motion.json`
  - `camera-motion-provenance.json`

### Firmware

Entire source tree, excluding builds/evidence:

- `firmware/CMakeLists.txt`
- `firmware/keymap.json`
- `firmware/sdkconfig.defaults`, `.rev3`, `.legacy`, `.diagnostics`
- `firmware/.clang-format`
- `firmware/README.md`
- `firmware/components/`
- `firmware/main/`
- `firmware/host/`
- `firmware/tests/`
- `firmware/tools/`
- `firmware/docs/`
- `firmware/diagnostics/`

### Datasheets

`hardware/datasheets/` — all archived primary datasheets, references, and source register. The Newhaven NHD-3.5-640480EF-MSXP-CTP Rev 4 datasheet is **not** present in the source tree; it is only cited by URL.

### Current status/handoff documents

- `docs/AI_HANDOFF.md`
- `docs/schematic-closure-status.md`
- `docs/phase27-sourceable-parts-review.md`
- `docs/phase27-home-build.md`
- `docs/phase27-prototype-completion.md`
- `docs/phase27-electrical.md`
- `docs/phase27-mechanical.md`
- `docs/phase27-firmware.md`
- `docs/phase27-keyboard-alignment.md`
- `docs/phase27-photo-storage.md`
- `docs/phase27-camera-actuator-fit.md`
- `docs/phase27-case-fastener.md`
- `docs/phase27-usb-connector.md`
- `docs/phase27-usb-center-clearance.md`
- `docs/phase27-j1-integration.md`
- `docs/phase27-endpoint-review.md`
- `docs/phase27-exam-threat-model.md`
- `docs/home-build-camera-display-selection.md`
- `docs/home-build-camera-module2-host-interface.csv`
- `docs/home-build-motor-battery-selection.md`
- `docs/home-build-side-button-selection.md`
- `docs/manual-layout-handoff.md`
- `docs/pcb-completion-guide.md`

## Excluded

- `.git/` — no history, no remote, no branch data.
- `firmware/build-*/` — all generated target/host builds.
- `firmware/preview-session*/` — preview state and journals.
- `firmware/validation/` — generated logs, screenshots, and historical evidence.
- `hardware/validation/` — generated ERC/DRC/audit evidence, screenshots, and historical reports.
- `hardware/.history/` — local KiCad backups.
- `hardware/rev1/phase17/` — historical candidate boards and routing studies (≈86 MB).
- `hardware/rev1/validation/`, `routing/`, `quilter-review/` — historical candidate evidence.
- `hardware/mechanical/cad/` — older Phase 5 editable CAD (≈27 MB).
- `hardware/mechanical/phase5/`, `history/` — historical studies.
- `hardware/mechanical/fusion360/Phase27Prototype/baseline/` — pre-Phase27 baseline archive (≈12 MB).
- Most `hardware/mechanical/fusion360/Phase27Prototype/reports/` — retained only the selected summary reports.
- `releases/` — stale historical release packages.
- `output/` — old generated PDFs.
- `.tools/`, `.venv-cad/`, `.pytest_cache/`, `__pycache__/` — toolchains, virtual environments, caches.
- `temp-module-schematic/`, `camera-schematic.png` — unlinked review artifacts.
- Original `README.md` — stale October counts; replaced by the curated `README.md`.
- Stale contract/status files such as `hardware/rev1/board-contract.json`, `footprint-status.md`, and `unassigned-footprints.csv` — superseded and misleading.
- Stale historical phase handovers and candidate reviews under `docs/` — retained only the current Phase 27 set.

## Known issues in this copy

These are carried over because they are part of the current project state:

- J62 now has an assigned Molex/Ultra Librarian footprint. The layout-input verifier has been updated to 246 components and passes 246/246 footprints with default ERC 0/0; the PCB remains unsynchronized with 87 expected parity findings.
- `hardware/docs/pin-allocation.md` still contains stale SD/touch rows; the current netlist uses GPIO12/13 for SPI flash and leaves GPIO39–44 unconnected.
- `hardware/rev1/bom.csv` is structurally complete but not order-ready: the BOM now has 252 rows, and price/availability/qualification coverage remains incomplete. The external-placeholder rows still need review.
- `python -m pytest hardware/tools` is not a clean gate: roughly 158 pass / 10 fail / 3 error, mostly stale fixtures or script-style tests that require a netlist argument.
- No license file exists.
- No physical hardware has been built, powered, programmed, or tested.

## Integrity

`SHA256SUMS.txt` contains SHA-256 hashes for every copied file except itself. Verify from the destination root with:

```powershell
Get-Content SHA256SUMS.txt | ForEach-Object {
  $hash, $path = $_ -split '  ', 2
  $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLower()
  if ($actual -ne $hash) { Write-Error "Hash mismatch: $path" }
}
```
