# Phase 27 — approved J1 connector integration

25 October 2026. Owner decision: **“Approve J1 connector only.”** Rev1 remains **DESIGN IN PROGRESS**.

Production J1 now specifies **GCT USB4105-GF-A**, the unsuffixed 0.95 ±0.15 mm stake version. The existing USB2 16-contact symbol is retained, with the reviewed footprint `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal`. The manufacturer [B4 drawing](https://gct.co/files/drawings/usb4105.pdf) and [specification](https://gct.co/files/specs/usb4105-spec.pdf) remain the part evidence. This increment reused the prior manufacturer review; it did not obtain a new procurement quote.

## Exact scope

- `hardware/schematics/usb.kicad_sch`: J1 value, footprint and datasheet updated; explicit MPN and Manufacturer fields added. Existing symbol identity, coordinates, orientation, pin UUIDs and nets retained.
- `hardware/rev1/bom.csv` and `hardware/docs/prototype-bom.csv`: J1 row only updated. Other parts and prices remain untouched.
- `hardware/docs/component-selection.md`: connector-only approval recorded. Whole-port protection, input-current policy and physical qualification remain separate gates.

No PCB synchronization or edits. No charging enabled: JP1 remains open/unfitted. No Fusion geometry changed in this increment. The existing native X74.5 mm connector reservation is still a dimensional study, not a physical plug-fit result.

Exact originals, all protected production hashes and the preceding electrical audit are recoverable under `D:\popcalc-offload\phase27-j1-approved\before\`. The historical `hardware/validation/phase27-current/` evidence is preserved; its strict baseline now intentionally rejects the approved source change.

## Verification

Current evidence: `hardware/validation/phase27-j1-approved/`. The audit explicitly allows only the approved J1 value/footprint annotation delta against the recorded post-flash netlist, while requiring every electrical pin/net membership to match. The independent delta verifier also compares the complete parsed schematic and all non-J1 BOM rows against the exact recovery copies.

```powershell
python hardware/tools/phase27_electrical_audit.py --approved-j1
python hardware/tools/phase27_parts_review.py --approved-j1
python hardware/tools/phase27_verify_j1.py
```

`phase27_integrate_j1.py` is the completed one-shot migration and refuses to overwrite its recovery directory. Do not rerun it as a validation command. The isolated USB proposal retains its historical review status and is not the current production authority.

Executed with KiCad 10.0.5:

| Check | Result |
| --- | --- |
| Production references / pin memberships / nets | 198 / 537 / 169, electrical memberships unchanged |
| J1 terminal/net comparison | All 17 retained |
| Default ERC | 0 errors / 150 warnings (isolated pin labels) |
| Expanded ERC | 0 errors / 155 warnings (150 isolated pin labels, 5 footprint filters) |
| PCB DRC | 0 geometric violations / 341 unconnected items / 58 parity findings |
| Loaded footprint pin coverage | 189; coverage alone is not full qualification |
| Unassigned footprints | 9: D50, J2, J3, J4, JP1, SW50–SW53 |
| PCB | 4 copper layers, 1.6 mm nominal, 150 footprints, 0 tracks/vias/zones |

The native GCT land recheck passed: 17 symbol terminals, 12 physical signal solder lands, four shell stakes and two locator holes. The local library footprint hash is `012da5bac71f8e9d4f59d0f7041c3cd8e1e5af3a3d297354b974f61ab24e8691`; fresh land evidence is on the SD card under `D:\popcalc-offload\phase27-j1-approved\native-land.json`. That reused review function retains its historical proposal wording; the production approval authority is this owner's decision and `j1-delta.json`.

The production PCB SHA-256 remains `e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3`. Of the 23 protected production files, only the USB schematic changed; its complete parsed content differs only in the five approved J1 properties. Both BOMs differ in their J1 row only. Native footprint loading, ERC, DRC and source-delta checks actually ran; no physical test occurred. The 48 production references absent from the PCB still include J1. No new board component was placed.

## Remaining physical gates

Actual connector, cable nose/overmould, shell stakes, solder process, PCB-face orientation, board-edge setback, case access and retention require checking together. The 0.95 mm stakes do not span a nominal 1.6 mm PCB; assembly/retention must be qualified. Connector ratings do not authorize a system voltage/current or PD function. No placement, routing, ordering or manufacturing release is implied.
