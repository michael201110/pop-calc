# pop!calc hardware

Open the [KiCad 10 main project](popcalc.kicad_pro) for the audited Rev1 PCB. The [25 November fabrication release](fabrication/rev1-20261125-pcb-audit/RELEASE.md) includes 1.00 mm four-layer main board data, the 0.80 mm rigid Focus adapter and the speaker contact carrier.

The [home-build guide](../docs/home-build.md) takes the assembled board through unpowered inspection and isolated bench bring-up. The display is the [Focus E30RA-I-MS550-N](focus-display-adapter/README.md), with no touch connection. The [slim enclosure](mechanical/README.md) belongs to the later thin-redesign prototype. Its display and camera harnesses use a different interface.

The following records describe earlier milestones.

> Current21 October2026: [storage architecture revision](docs/storage-architecture-revision.md) — microSD removed from production;188 refs,178 assigned /10 unassigned lands. External64MiB NOR is review-only, awaiting exact approval. Unified two-layer PCB byte-identical; defaultERC0/150, expanded0/156. DESIGN IN PROGRESS; charging disabled. Earlier counts and SD recommendations below are historical.

> Current Phase20: [schematic consistency and integration handover](../docs/phase20-handover.md) — six corrected power/SD/service annotations, source-derived selection/interface contracts and a fault-tested host journal reference. No approved-choice-dependent circuit adopted; PCB/rules and554pin assignments preserved. ERC0/150, expanded0/156;190 footprints /10 unassigned. DESIGN IN PROGRESS; charging disabled. Earlier milestones below are historical.

> Current Phase19D: [electrical solutions and decision handover](../docs/phase19d-handover.md) — proposed complete SD power/isolation circuit, scoped regulator DRC fixture and bulk-session partition budget; no unapproved architecture applied. ERC0/150, expanded0/156;190 footprints /10 unassigned. PCB and live rules byte-identical; charging disabled. DESIGN IN PROGRESS. Older phase entries below are historical.

> Current Phase19C: [electrical integration handover](../docs/phase19c-handover.md) — selected U4 RNM15 footprint assigned;190 assigned /10 unassigned. Its0.15mm pad gap needs explicit fabrication/layout approval. ERC0/150, expanded0/156; PCB unchanged. Review-only flash proposals validated; SD/camera/display decisions remain open.

> Current Phase19B: [electrical audit and handover](../docs/phase19b-handover.md) — ERC0 errors /150 warnings;200 refs,189 assigned footprints. PCB untouched; two obsolete-touch net names await your schematic-to-PCB sync. SD power-up, camera carrier, panel supply and pack qualification remain blocked. Older counts below are historical.

> Phase19 schematic implementation: [current closure record](docs/phase19-schematic-closure.md) — microSD endpoint added and statically checked;200 schematic refs,150 existing PCB placements. PCB remains unchanged; display/camera/flash integration dependencies remain.

> Phase19 — Component Selection & Schematic Closure: [current hardware completion tracker](docs/component-selection.md). User-selected candidates recorded; integration/qualification pending. Documentation-only update.

> Current Rev1: [single-board handover](../docs/phases17-18-handover.md) — one two-layer PCB,150 placements, zero tracks/vias/fills. Split-board sources archived. Shared-plane mechanical fit awaits Fusion; older milestones below are historical.

> Phases 15–16 engineering milestone: [../docs/phases15-16-handover.md](../docs/phases15-16-handover.md) — routed keyboard subset and editable mechanical candidate; Rev1 DESIGN IN PROGRESS, native Fusion execution pending.

# Hardware workspace

[Phases11–12 hardware status](docs/phase11-12-hardware-status.md): native designs preserved; four unapplied dimensioned tolerance candidates; component/assembly/manufacturing gates remain BLOCKED.

[Recovered Phases 8–10 handover](docs/phases8-10-handover.md), reverified 20 October 2026, records exact inventory, commands and release blockers. Project-default ERC is0 errors/221 warnings; a separate diagnostic enabling four default-ignored categories reports0 errors/229 warnings. The statements below about no ignored checks apply to DRC.

Open `popcalc.kicad_pro` in KiCad10. Current reports: [Phase8 qualification](docs/phase8-summary.md), [Phase9 firmware](../firmware/docs/phase9-summary.md), [Phase10 Rev A candidate](docs/phase10-summary.md). **ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE.**

Ten schematic sheets,188 refs/164 nets, all88 module pads and49 key paths independently checked.49 EVP0AFB65 switch lands/MPNs are newly assigned; every original value/net membership and approved mechanical centre is preserved.175 assigned footprints have native pin coverage;13 remain unassigned. ERC0 errors/221 unchanged isolated-label warnings.

Four native candidates: main `popcalc.kicad_pcb`, keyboard/USB/service files in `pcb/`.104 refs placed/84 unplaced.98 local same-pin switch links use294 segments,49 active keepout areas; no vias or copper zones, no power/high-speed or complete matrix routing. DRC0 geometric violations on the subset,144 unconnected connection items,182 missing-footprint main-only findings. No ignored audit checks or exclusions. [Current drawing](validation/phase10/placement-overview.svg), [validation](docs/phase10-validation.md), [BOM](docs/prototype-bom.csv), [pad audit](validation/phase8/footprint-pad-audit.csv), [GPIO report](docs/gpio-allocation-phase8.csv).

Editable CAD under `mechanical/cad/`; new `phase10_integration.py` and six separate STEP exports in `phase10-exports/`.180×95×14mm, square corners and49 approved round key centres preserved. Rigid checked paths clear; four critical variation examples have no positive margin, and actual cables/mechanisms/retention/thermal/RF remain unqualified. [Mechanical review](docs/phase10-mechanical-review.md).

Read [gates](docs/phase10-release-gates.md), [architecture/routing](docs/phase10-architecture.md), [bring-up](docs/rev-a-bringup.md), [testpoint map](docs/rev-a-testpoints.csv), [cost](docs/rev-a-cost.md), [blockers](docs/rev-a-blockers.md). Charging remains disabled. Manufacturing files are withheld. No physical testing, purchase/order, remote or push occurred.

The source-derived module and switch libraries are project-local; installed standard KiCad10 libraries are also needed. Child-board library registration is in `pcb/fp-lib-table`. Historical generators and new candidate generators replace named outputs; do not run over later manual edits. After `phase10_boards.py` exits, run `phase10_restore_rules.py` to retain reviewed project audit settings. Original Phase5/7 studies and pre-Phase10 native files are preserved; their historical counts no longer describe the current candidate.

