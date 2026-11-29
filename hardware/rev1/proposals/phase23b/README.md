# Phase23B approval-only circuit

Open `photo-flash-review.kicad_sch` in KiCad10; companion project/library tables resolve local review symbols and flash land. `photo-flash-review.pdf` is the visually reviewed one-page rendering. This is not the production schematic.

Proposal B: CLK12, MOSI13, MISO34, CS53, with47k HOST_MISO pull-up. GPIO34 remains a strap. All proposed production pins remain NC until approval.

`bom.csv`: ten physical candidates. `module-connections.csv`: four GPIO/domain/pad mappings. `pin-net.csv`: exported physical component memberships. X401 is a nonphysical boundary with actual existing module pad numbers, excluded from BOM/PCB export; no new connector is proposed. `mapping-changes.csv` documents the CS/MISO swap.

See `../../../docs/phase23b-photo-flash.md` for electrical reasoning and `../../../../docs/phase23b-handover.md` for results. Earlier proposal A remains unchanged in the sibling `spi-nor` directory.

Recheck from repository root: `& hardware/tools/verify_phase23b.ps1`. Regeneration scripts `phase23b_review.py` and `phase23b_data.py` only write this isolated review package/evidence; they are not production integration tools. Production approval and physical qualification remain outstanding.
