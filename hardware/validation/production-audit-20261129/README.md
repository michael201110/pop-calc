# Rev1 front-side PCB production audit — 29 November 2026

## Verdict

**The PCB artwork is CAD-clean and internally consistent. The release package is not production-ready.**

- **Bare-board first article:** conditional go, after correcting the schematic/release metadata and confirming the fab stackup.
- **Assembled first article:** conditional go, after the 57 consignment parts are approved and the assembly preview is signed off.
- **Volume production:** **no-go** until the schematic metadata is fixed, the stackup/impedance is confirmed, and a first article passes physical qualification.

The board is `hardware/popcalc.kicad_pcb`, title **“pop!calc Rev1 main PCB”**, revision **“Rev1 front assembly”**, dated **2026-11-29**. SHA-256: `c83addcddf1c7b22b964fad22565179bd2979512507e61293fc18edec19e9df0`.

## Release identity

| Item | Value |
|---|---|
| Board | `hardware/popcalc.kicad_pcb`, 245 footprints, 4 copper layers, all footprints on F.Cu |
| Assembly | 231 front placements, 0 rear; one front stencil only |
| Package | `hardware/fabrication/rev1-20261129-single-sided/` |
| Package ZIP | SHA-256 `266f01c097b620be510c61a94346205a3d5a6fc7b7e22fe8aa0b7904f553eb2f` |
| Main Gerber ZIP | SHA-256 `1994d7ec0a3bce72823a01da81e6b8586b0ac27847bd850ca94a9b83187c26f1` |
| BOM / consignment | 60 BOM lines; 231 references; 174 catalog, 57 quote/consignment |
| Stackup | 4-layer, 1.0192 mm including mask, 0.9992 mm copper/dielectric, ENIG, JLC3313 1.0 mm class |
| Fiducials | 3 on F.Cu and 3 on B.Cu, 1.0 mm copper with 2.0 mm mask openings |

## Blockers

### 1. Critical — the schematic still says “NOT FOR FABRICATION”

The PCB title block is current, but the **root schematic and every child sheet still carry the old engineering-draft metadata**:

- revision `0.2 - engineering draft`
- date `2026-10-19`
- comment `NOT FOR FABRICATION - unresolved interfaces documented in docs/`

The production netlist in the package contains the same flags:

```xml
<rev>0.2 - engineering draft</rev>
<date>2026-10-19</date>
<comment number="1" value="NOT FOR FABRICATION - unresolved interfaces documented in docs/"/>
```

Affected sheets include the root, Processor, Power, USB-C, Display, Keypad, Camera, Storage, Debug, Exam, Motor and Speaker sheets. The root sheet note also still says **“nominal 1.6 mm”** and **“No tracks, vias or copper fills”**, which directly contradicts the released **1.0 mm, fully routed** Rev1 board.

This must be corrected across all sheets, then ERC, parity, the netlist and the package must be regenerated. A production package cannot ship with “NOT FOR FABRICATION” in its netlist.

### 2. High — the package netlist was generated from an off-repo copy

`main/check/schematic-netlist.xml` records:

```xml
<source>D:\popcalc-offload\pcb-hardening-20261129\rev1\popcalc.kicad_sch</source>
```

The production netlist must be reproducible from the repository source, not a file on the `D:` drive. Regenerate it from `hardware/popcalc.kicad_sch` after the title-block fix.

### 3. High — the stackup document contradicts the release

`hardware/docs/pcb-stackup.md` still says:

- **“Rev1 remains DESIGN IN PROGRESS.”**
- **“Do not release this as a manufacturing specification.”**
- copper finish is unselected (`None`) and `dielectric_constraints no`
- **“U4 is not currently placed.”**

The board file has `copper_finish "ENIG"`, `dielectric_constraints yes`, and U4 is placed. The document is stale. Either update it to the Rev1 release or mark it clearly historical; a production reviewer must not read “do not release” in the current tree.

### 4. High — no physical qualification exists yet

Every evidence file records that hardware was not tested:

| Evidence | Flag |
|---|---|
| `main/check/release-counts.json` | `hardware_qualified: false` |
| `pcb-power-display-20261129/signal-proof.json` | `measured_on_hardware: false` |
| `pcb-power-display-20261129/cap-fit.json` | `physical_test: false` |
| `pcb-power-display-20261129/pin-paths.json` | `physical_cable_continuity_test: false` |
| `single-sided-20261129/fit-battery-harness.json` | `hardware_qualified: false` |
| `single-sided-20261129/j2-service-access.json` | `hardware_qualified: false` |
| `single-sided-20261129/fusion-clearance.json` | `physical_tests_run: false` |
| `fusion360/V7/manifest.json` | no physical test |

First-article acceptance still requires boot, USB enumeration in both plug orientations, a stable 3.3 V rail through load steps, display bring-up, J2/harness insertion, connector orientation checks and battery/charge qualification. These are release gates, not optional follow-ups.

### 5. High — 57 of 231 placements are consignment or quote-only

The BOM leaves 57 parts on six lines: **SW1–SW52**, **D50**, **U1**, **J2**, **SW53** and **U401**. Exact U1 module version, J2, SW53 gold-contact variant and U401 M-variant must be source-approved, and feeder rotations/overage must be confirmed in the assembly preview. The release itself says “assign exact part” and “confirm inventory and overage.”

### 6. High — fab stackup and impedance are not confirmed

The package asks for **1.00 mm four-layer FR-4, ENIG, 1 oz outer / 0.5 oz inner**, 90 Ω USB FS, 100 Ω MIPI and 50 Ω RF. No fabricator quote, impedance coupon result or pressed-stack confirmation is in the package. The board cannot be called production-qualified until the fab confirms the offered construction and the coupon geometry.

### 7. Medium-high — battery harness clearance is only 0.015 mm nominal

`fit-battery-harness.json` reports **0.015 mm** between each 26 AWG battery lead envelope and the J2 mounted header. The 0.41 mm figures in the release apply to the sleeve and PCB edge, not the connector body. Confirm this is the intended mated exit geometry and validate it with the actual harness and connector tolerances. A 0.015 mm nominal gap will not survive normal wire and overmold tolerances.

### 8. Medium — the linked old release still contains bottom-J2 assembly instructions

The new package links to `rev1-20261125-pcb-audit/RELEASE.md` for stackup details. That document is marked historical at the top, but its assembly section still says **“Schedule bottom J2 assembly first”** and **“main bottom J2”**. The new release correctly says front J2. Point the new package at a current stackup section or update the old assembly note so a reader cannot follow the superseded two-sided process.

### 9. Medium — stress-width margins

The nominal board is DRC-clean. The 120% trace-width sensitivity case produces **504 clearance findings, 24 items-not-allowed, 4 copper-edge-clearance findings and 44 differential-pair-gap findings**; the 75% case has **2 dangling tips**. Both cases still report zero opens and zero shorts, and the report explains the 2 tips. This is a process-margin warning, not a nominal defect: the narrow 0.1191 mm CSI/DSI traces and the 0.15 mm local rules need the fabricator’s etch/registration and impedance review.

### 10. Low — IPC record count mismatch

`pcb-hardening-20261129/README.md` says **1,472 Rev1 test records**. The package’s `popcalc.ipc356` contains **1,489 records** (`317`: 649, `327`: 836, `367`: 4), and `manufacturability.json` records 1,489. Update the note.

## What passed

| Check | Result |
|---|---|
| Independent KiCad DRC | 0 violations, 0 unconnected, 0 parity |
| Independent KiCad ERC | 0 violations |
| Footprint side | 245/245 on F.Cu; B.Cu footprint rule present |
| Assembly data | 231 CPL refs = 231 BOM refs = 231 sourcing refs; 0 rear |
| Board-to-CPL poses | 0 mismatches; J2 `(61.880, 86.100, 0°)`; D50 `(121.243, 120.559, 180°)` |
| Excluded from assembly | only JP1 and 13 test points; J60 is a real fitted FPC connector |
| Gerbers / drill / IPC | package matches folder; front-only stencil; 1,489 IPC records; 999 terminator |
| Fiducials | 3 per side with mask openings |
| Mounting | no dedicated PCB screw holes; the 4 NPTH features are J1 and SW53 stakes. The V7 case uses permanent PCB guides; confirm guide retention and service handling |
| C14–C17 cap fit | no intersections; nearest moving stem 2.02 mm; swept sleeve 0 |
| PCB insertion | 96 poses, 0 interferences |
| J2 service access | 59 poses, 0 interferences |
| DC feed | J3→JP3 25.3 mΩ; U4→JP3 35.5 mΩ; 44/62 mV at 1.753 A, 62/88 mV hot/85% copper |
| DSI impedance screen | 97–104 Ω at 0.150 mm; pair skew < 0.08 mm; 3 added ground vias |
| Fusion fit | 25 named parameters; 49 keys; 3 documented overlaps, 0 PCB-case or battery-case cross-group hits |

## Recommended sequence

1. Update all schematic title blocks and root notes to the Rev1 front-assembly revision; remove “NOT FOR FABRICATION”; replace “1.6 mm / no tracks/vias” with the 1.0 mm routed description.
2. Regenerate ERC, parity, netlist, BOM/CPL, Gerbers/drill/IPC and the package from the repository source. Confirm the netlist `<source>` is the repo path.
3. Update or archive `hardware/docs/pcb-stackup.md`; remove “DESIGN IN PROGRESS / do not release” and the “U4 not placed” statement.
4. Get the fabricator’s written 1.0 mm JLC3313-equivalent stackup, ENIG finish and 90/100/50 Ω impedance review, with coupon/tolerance.
5. Approve the 57 consignment parts and all rotations in the assembly preview.
6. Order one front-side first article. Run the documented power, USB, display, J2/harness and charger tests; record results against this board hash.
7. Only then tag a production release and re-run the full release checker.

## Evidence

- [Independent DRC report](drc-new-rev1.rpt) · [Independent ERC report](erc-new-rev1.rpt)
- [Release counts](../../fabrication/rev1-20261129-single-sided/main/check/release-counts.json) · [DRC JSON](../../fabrication/rev1-20261129-single-sided/main/check/drc.json) · [ERC JSON](../../fabrication/rev1-20261129-single-sided/main/check/erc.json)
- [Manufacturability](../../fabrication/rev1-20261129-single-sided/main/check/manufacturability.json) · [Placement delta](../../fabrication/rev1-20261129-single-sided/main/check/placement-delta.json)
- [Netlist showing NOT FOR FABRICATION](../../fabrication/rev1-20261129-single-sided/main/check/schematic-netlist.xml)
- [Stackup document](../../docs/pcb-stackup.md)
- [Power and display review](../pcb-power-display-20261129/README.md) · [Order check](../pcb-order-check-20261129/README.md) · [Hardening review](../pcb-hardening-20261129/README.md)
- [Front-side fit validation](../single-sided-20261129/README.md)
- [Release README](../../fabrication/rev1-20261129-single-sided/RELEASE.md) · [First-article guide](../../../docs/first-article-release.md) · [Home build](../../../docs/home-build.md)
