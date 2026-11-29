# Rev1 front-side PCB production audit — 29 November 2026

This file records the earlier release checks. The current PCB and package include the later solder-mask and via corrections. [First-unit electrical and assembly review](../first-unit-pcb-review-20261129/README.md)

## Re-audit — commit `9522042`

The release metadata was reconciled after the first audit. Current state:

**Resolved:**

- **PROD-01:** all 12 main schematic sheets now read **Rev1 front assembly / 2026-11-29**; the `NOT FOR FABRICATION` flags are gone. The root notes no longer claim 1.6 mm or “no tracks, vias or copper fills.”
- **PROD-02:** the package netlist source is now **`hardware/popcalc.kicad_sch`**, and `release-source.json` records the hashes of the board, project, rules, libraries and all 12 schematic sheets. The netlist has 245 components and 205 nets.
- **PROD-03:** `hardware/docs/pcb-stackup.md` now matches the Rev1 front-assembly board: 1.00 mm class, ENIG, dielectric constraints enabled, U4 fitted, stress screen documented.
- **PROD-08:** the 25 November release notes and the copies inside the ZIPs describe the rear J2 as archival and link to the 29 November front-assembly instructions.
- **PROD-10:** the hardening note now records 1,472 records at the hardening step and **1,489 current** records.

**Current verdict:**

- **First-article package:** internally consistent, traceable and ready for a first-article quote.
- **Volume production:** still hold, as the release README states, pending fab stackup/impedance/coupon results, consignment approval and physical qualification.

The detailed findings below record the pre-fix audit; resolved items are marked.

## Verdict

**The PCB artwork is CAD-clean. The first-article package is now internally consistent; volume production remains gated by physical qualification, fab stackup/impedance confirmation and supply-chain approval.**

- **Bare-board first article:** go for a quote/order after the fabricator accepts the CAM, stackup and coupon plan.
- **Assembled first article:** go after the 57 consignment parts and the front placement preview are approved.
- **Volume production:** **no-go** until a first article passes the documented physical qualification and the fab results are accepted.

The board is `hardware/popcalc.kicad_pcb`, title **“pop!calc Rev1 main PCB”**, revision **“Rev1 front assembly”**, dated **2026-11-29**. SHA-256: `c83addcddf1c7b22b964fad22565179bd2979512507e61293fc18edec19e9df0`.

## Release identity

| Item | Value |
|---|---|
| Board | `hardware/popcalc.kicad_pcb`, 245 footprints, 4 copper layers, all footprints on F.Cu |
| Assembly | 231 front placements, 0 rear; one front stencil only |
| Package | `hardware/fabrication/rev1-20261129-single-sided/` |
| Package ZIP | SHA-256 `d83b75ef2d902bc2d04c5a852f31eb508c8ed9b2ffba533ed89d16c1f51ab90f` |
| Main Gerber ZIP | SHA-256 `1994d7ec0a3bce72823a01da81e6b8586b0ac27847bd850ca94a9b83187c26f1` |
| BOM / consignment | 60 BOM lines; 231 references; 174 catalog, 57 quote/consignment |
| Stackup | 4-layer, 1.0192 mm including mask, 0.9992 mm copper/dielectric, ENIG, JLC3313 1.0 mm class |
| Fiducials | 3 on F.Cu and 3 on B.Cu, 1.0 mm copper with 2.0 mm mask openings |

## Findings from the pre-fix audit

### 1. Critical — the schematic still says “NOT FOR FABRICATION” **(resolved in 9522042)**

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

This was corrected in `9522042`; the pre-fix state is recorded here. A production package cannot ship with “NOT FOR FABRICATION” in its netlist.

### 2. High — the package netlist was generated from an off-repo copy **(resolved in 9522042)**

`main/check/schematic-netlist.xml` records:

```xml
<source>D:\popcalc-offload\pcb-hardening-20261129\rev1\popcalc.kicad_sch</source>
```

The production netlist must be reproducible from the repository source, not a file on the `D:` drive. This was corrected in `9522042`; the package netlist now names `hardware/popcalc.kicad_sch` and `release-source.json` records the source hashes.

### 3. High — the stackup document contradicts the release **(resolved in 9522042)**

`hardware/docs/pcb-stackup.md` still says:

- **“Rev1 remains DESIGN IN PROGRESS.”**
- **“Do not release this as a manufacturing specification.”**
- copper finish is unselected (`None`) and `dielectric_constraints no`
- **“U4 is not currently placed.”**

The board file has `copper_finish "ENIG"`, `dielectric_constraints yes`, and U4 is placed. The document was stale. It was updated in `9522042`; the stackup document now matches the Rev1 front-assembly release.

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

### 8. Low — the historical 25 November release gave rear-J2 assembly instructions **(resolved)**

The pre-fix package linked to `rev1-20261125-pcb-audit/RELEASE.md` for stackup details. The document was marked historical at the top and its assembly section still said **“Schedule bottom J2 assembly first”** and **“main bottom J2”**. The new release correctly says front J2. The current package links to the Rev1 stackup. The dated 25 November notes now direct new orders to the 29 November front-assembly release. [Updated archive notes](../../fabrication/rev1-20261125-pcb-audit/RELEASE.md)

### 9. Medium — stress-width margins are documented and require CAM review

The nominal board is DRC-clean. The 120% trace-width sensitivity case produces **504 clearance findings, 24 items-not-allowed, 4 copper-edge-clearance findings and 44 differential-pair-gap findings**; the 75% case has **2 dangling tips**. Both cases still report zero opens and zero shorts, and the report explains the 2 tips. This is a process-margin warning, not a nominal defect: the narrow 0.1191 mm CSI/DSI traces and the 0.15 mm local rules need the fabricator’s etch/registration and impedance review.

### 10. Low — IPC record count mismatch **(resolved in 9522042)**

`pcb-hardening-20261129/README.md` said **1,472 Rev1 test records** at the hardening step. The package’s `popcalc.ipc356` contains **1,489 records** (`317`: 649, `327`: 836, `367`: 4), and `manufacturability.json` records 1,489. The note was updated in `9522042` to distinguish the hardening-step count from the current 1,489.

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

1. Get the fabricator’s written 1.0 mm JLC3313-equivalent stackup, ENIG finish and 90/100/50 Ω impedance review, with coupon/tolerance and CAM acceptance.
2. Approve the 57 consignment parts and all rotations in the front placement preview.
3. Order one front-side first article.
4. Run the documented power, USB, display, J2/harness and charger tests; record results against board hash `c83addcd…`.
5. Only then tag a production release and re-run the full release checker.

## Evidence

- [Independent DRC report](drc-new-rev1.rpt) · [Independent ERC report](erc-new-rev1.rpt)
- [Release counts](../../fabrication/rev1-20261129-single-sided/main/check/release-counts.json) · [DRC JSON](../../fabrication/rev1-20261129-single-sided/main/check/drc.json) · [ERC JSON](../../fabrication/rev1-20261129-single-sided/main/check/erc.json)
- [Manufacturability](../../fabrication/rev1-20261129-single-sided/main/check/manufacturability.json) · [Placement delta](../../fabrication/rev1-20261129-single-sided/main/check/placement-delta.json)
- [Current schematic netlist](../../fabrication/rev1-20261129-single-sided/main/check/schematic-netlist.xml)
- [Stackup document](../../docs/pcb-stackup.md)
- [Power and display review](../pcb-power-display-20261129/README.md) · [Order check](../pcb-order-check-20261129/README.md) · [Hardening review](../pcb-hardening-20261129/README.md)
- [Front-side fit validation](../single-sided-20261129/README.md)
- [Release README](../../fabrication/rev1-20261129-single-sided/RELEASE.md) · [First-article guide](../../../docs/first-article-release.md) · [Home build](../../../docs/home-build.md)
