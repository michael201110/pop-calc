> Current21 October2026: four-layer unified Rev1 approved and implemented (archive reference `../docs/four-layer-conversion.md`). **Four layers are FINAL unless the designer explicitly revisits them.** Nominal1.6mm; factory stack/impedance unqualified. No placement,routing,vias,zones,outline,schematic or DRC-rule changes. Designer owns placement/routing/Fusion. Older two-layer/split-board statements below are historical. DESIGN IN PROGRESS; charging disabled.

> Current21 October2026: storage architecture revision (archive reference `../docs/storage-architecture-revision.md`) — microSD removed from production;188 refs,178 assigned /10 unassigned lands. External64MiB NOR is review-only, awaiting exact approval. Unified two-layer PCB byte-identical; defaultERC0/150, expanded0/156. DESIGN IN PROGRESS; charging disabled. Earlier counts and SD recommendations below are historical.

> Latest ERC cleanup: 0 errors /170 warnings (archive reference `../docs/phase19-erc-cleanup.md`). Two unused charger outputs now explicit NC; remaining findings are23 genuine unfinished interface signals. No ERC settings or PCB edits. Earlier172-warning snapshot below is historical.

> Phase19 schematic implementation: current closure record (archive reference `../docs/phase19-schematic-closure.md`) — microSD endpoint added and statically checked;200 schematic refs,150 existing PCB placements. PCB remains unchanged; display/camera/flash integration dependencies remain.

# Rev1 — single-board placement draft

Open `../popcalc.kicad_pro`. Canonical PCB: `../popcalc.kicad_pcb`. Two copper layers,150 placements, zero tracks/vias/fills. 38 unplaced references and12 unassigned footprints. Split boards are archived and removed from active use.

Current handover (archive reference `../../docs/phases17-18-handover.md`), [architecture](architecture.json), [allocation](reference-reconciliation.csv), audit (archive reference `validation/audit.json`), [STEP](step/). Historical reports and checkpoints describe earlier designs; they do not override the current handover.
> **Current inventory notice, 27 October 2026:** `unassigned-footprints.csv` is a historical snapshot, not the current production footprint list. In particular, it still calls J1's USB connector unspecified and leaves J4 and D50's footprints blank; the current production BOM identifies these parts and their assigned footprints. The 26 October native schematic audit checked 223 assigned footprints and pad mappings. This does **not** mean those parts are placed on the PCB, that every interface is complete, or that their physical fit is qualified. See [the current handoff](../../docs/AI_HANDOFF.md) and `hardware/rev1/bom.csv` for the latest state. The PCB has not been synchronized merely because the schematic footprint is assigned.

