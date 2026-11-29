# pop!calc repository and Fusion audit — 28 November 2026

The follow-up inspection found **25 named user parameters** in the same Fusion v3 document. The new clearance check reports three modeled contacts the original interference summary missed. The results below record the original audit. [Current front-side validation](../single-sided-20261129/README.md) · [Engineering handoff](../../../docs/AI_HANDOFF.md)

## Scope and method

This audit covers the complete workspace and the live Fusion document **“pop!calc V7 - Complete Parametric Calculator v3”**. The baseline is the restored two-sided design, before the rejected single-sided conversion.

Checks performed:

- `python tools/check_first_article.py --json`
- KiCad 10.0.5 DRC, ERC and schematic parity on every current board
- Release package checksums, board hashes and BOM/CPL cross-checks
- Native host test binary (1,574 assertions) and target-image manifests
- Markdown link scan, `SHA256SUMS.txt` verification, duplicate-file scan, hardcoded-path scan
- Read-only Fusion API audit: document state, 509 component definitions, 481 parameters, 94 sketches, 21 root timeline features, 49 keys, bounding boxes, and interference
- No Fusion geometry, parameters or component positions were changed

**Verdict:** the electrical, firmware and release data are in strong shape. The repository-management and handoff layer is not. The live Fusion assembly is structurally healthy, but it is not archived in the repo and is only weakly parametric at the top level.

## Findings

| ID | Severity | Area | Finding |
|---|---|---|---|
| REPO-01 | **High** | Process | The workspace is **not a git repository**. There is no commit history, diff, branch protection or release tag. Rollback depends on ad-hoc file backups. |
| REPO-02 | **High** | Integrity | `SHA256SUMS.txt` is stale. Of 1,185 listed entries, **1,120 match, 60 mismatch and 5 are missing**; 2,895 current workspace files are not listed. It cannot verify the current tree. |
| REPO-03 | **High** | Documentation | `docs/AI_HANDOFF.md` is stale and contradicts the current release. It says the “current” board is the 12 November battery-flip board at SHA `83d9ef3a…`, with a 232-row CPL and the `rev1-20261112-battflip` package, and that Fusion has `pop!calc v12` open. Actual: 25 November audited Rev1 board at `d035c505…`, 231-row CPL, and Fusion V7 v3. It also links evidence outside the repo (`D:/popcalc-offload`, `C:/Users/michael/.codex/...`). |
| REPO-04 | **High** | Documentation | `hardware/README.md` is a historical phase log presented as the hardware index. It has **22 broken links** and stale counts (“188 refs”, “190 footprints”, “ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE”) that predate the 25 November release. The current boards have 245 and 251 footprints. |
| REPO-05 | **Medium** | Documentation | The local Markdown scan found **164 broken links** out of 755. Current entry points: `hardware/README.md` (22), `firmware/README.md` (1), `firmware/docs/build.md` (3). The remainder are historical phase documents referencing files omitted by the curated copy. |
| REPO-06 | **Medium** | Portability | **51 files reference the old `Documents/GitHub/popcalc` path** (47 are legacy Fusion scripts, plus two hardware tools and two documents). Those tools will not run from `pop-calc` without edits. `docs/AI_HANDOFF.md` and `docs/phase27-prototype-completion.md` also reference `D:/popcalc-offload` evidence outside the repo. |
| REPO-07 | **Medium-High** | Mechanical traceability | The live Fusion document is **not archived in the repository**. The repo contains V1–V6 F3D files plus a small V7 case archive (`hardware/mechanical/print-v7-exam/cad/popcalc-v7-exam-case.f3d`, 0.91 MB). There is no full V7 assembly F3D/STEP matching the open `V7 - Complete Parametric Calculator v3`. |
| REPO-08 | **Medium** | Mechanical maintainability | The live design has **481 parameters but 0 user parameters**. All are model parameters (`d1`, `d2`, …). There is no named top-level design table for body thickness, key pitch, display datum, wall thickness or critical clearances. |
| REPO-09 | **Medium** | Repository hygiene | The workspace is **936 MB** excluding `.tools`. `firmware/build-*` contributes **271.8 MB across 1,603 files**. Exact duplicate large files include a 14.3 MB V5 F3D in `_XRef_`, four copies of the 4.1 MB Waveshare STEP, duplicate datasheets, duplicate proposal boards and duplicate release artifacts. |
| REPO-10 | **Low-Medium** | Documentation | The live model’s pill wake button extends to X **46.48 mm** while the sleeve ends at **45.30 mm**, a **1.18 mm protrusion**. The build guide says to measure the side switch but does not state the intended protrusion. |
| FUS-01 | **Low** | Mechanical model | Raw group-vs-group interference reports 22–185 hits per pair, but all are **intra-group modeling overlaps** (component 3D models embedded in the PCB, socket parts, keycap legends). After filtering, **cross-group volumetric interference is 0 mm³** across all 11 tested interfaces. |
| DOC-01 | **Low** | Provenance | `COPY_MANIFEST.md` says the copy has “no build outputs, no validation archives”, but the workspace now contains both. It is a dated snapshot, not a current manifest. |
| DOC-02 | **Low** | Hygiene | `hardware/.history/` contains 5.3 MB of older board files and is not covered by `.gitignore`. |

## Fusion design audit

**Document:** `pop!calc V7 - Complete Parametric Calculator v3`, version 3, saved, not modified, units mm.

| Metric | Result |
|---|---|
| Unique component definitions | 509 |
| Occurrences | 1,064 |
| Bodies | 1,432 |
| Parameters | 481 total, **0 user parameters** |
| Sketches | 94, **0 under-constrained** |
| Root timeline features | 21, **0 errors/warnings** |
| Key positions | **49/49**, each with cap, retainer, stem and legend |
| External references | 0 |
| Bodies without material | 0 |
| Non-solid or zero-volume bodies | 0 |
| Cross-group interference | **0 mm³** across 11 major interfaces |
| Overall bounds | **91.78 × 167.70 × 15.51 mm** |
| Sleeve envelope | **90.60 × 167.70 × 14.52 mm** |
| Key height above sleeve | **0.99 mm** |
| D50 position | `[-1.6, 77.7, 1.0142] .. [-0.8, 79.3, 2.1142]` mm, exactly matching `exam-optics-checks.json` |

The live model still uses the **passive display flex** and the thin main PCB, consistent with the restored two-sided release. Cross-group checks found no interference between the PCB, enclosure, battery fit reference, keypad, display, camera and speaker groups. The nonzero raw interference is internal to each group; for example, the ESP32-P4 module body overlaps the PCB laminate by 439.65 mm³, and the Hirose socket parts overlap each other. These are 3D-model artifacts, not assembly clashes.

The main Fusion concerns are therefore traceability and maintainability, not geometry health:

1. The complete V7 assembly is not saved as a repo artifact.
2. There are no named user parameters for the design’s critical dimensions.
3. The side-button protrusion is not documented.
4. Intra-group model overlaps should be excluded explicitly in future clash reports.

## Electrical, firmware and release checks

| Check | Result |
|---|---|
| Rev1 main PCB (`hardware/popcalc.kicad_pcb`) | 245 footprints (244 F.Cu / 1 B.Cu); DRC **0/0/0**; ERC **0** |
| Thin main PCB | 251 footprints (244 F.Cu / 7 B.Cu); DRC **0/0/0**; ERC **0** |
| Focus display adapter | 8 footprints, all F.Cu; DRC **0/0/0**; ERC **0** |
| Speaker contact carrier | 2 footprints, both F.Cu; DRC **0/0/0**; ERC **0** |
| Display flex | DRC **0/0** |
| Bench cable | DRC **0/0** |
| Rev1 package | Board hashes for main, adapter and carrier match; ZIP SHA-256 matches |
| Thin package | `tools/check_first_article.py` PASS; 236 placements (229 top / 7 bottom) |
| Rev1 assembly | 231 CPL rows (230 top / 1 bottom); 60 BOM lines |
| Adapter assembly | 8 top-side placements; 7 BOM lines |
| Firmware host tests | **PASS 1,574 assertions** |
| Target images | **6/6 PASS** (focus matrix, commissioning, qualified clockwise, camera probe, CSI, speaker probe) |

All release JSONs still state `physical_tests_run: false` or `hardware_qualified: false`. No physical first-article result is recorded.

## Recommended actions, in order

1. **Put the workspace under git** and commit the current audited state. Add `firmware/build*`, `.history/`, `__pycache__/` and other generated artifacts to `.gitignore`. Tag the thin and Rev1 release hashes.
2. **Regenerate or replace `SHA256SUMS.txt`.** Prefer per-release manifests plus a top-level manifest generated from the actual tree.
3. **Rewrite `docs/AI_HANDOFF.md`** for the 25 November release and the live V7 design, or move it to a dated history folder. Remove or clearly mark out-of-repo `D:/` evidence.
4. **Replace `hardware/README.md` with a current index** and move the phase-by-phase log to `docs/history/`. Fix the 22 broken links.
5. **Archive the live V7 Fusion assembly** as `popcalc-v7-complete-v3.f3d` and STEP, with a small manifest recording the document version and SHA-256.
6. **Add named user parameters** for the key mechanical variables, or document why model parameters are intentional. At minimum: body thickness, key pitch, display datum, wall thickness, keycap height, side-button protrusion and clearances.
7. **Fix the Fusion script paths.** Replace the hardcoded `C:/Users/michael/Documents/GitHub/popcalc` root with a `Path(__file__).resolve().parents[...]` expression. Same for the two hardware tools.
8. **Deduplicate and prune**: one canonical F3D per revision, one vendor STEP per project, one copy of each datasheet, no `_XRef_` duplicate.
9. **Document the side-button protrusion** and add it to the enclosure clearance checks.
10. **Add the filtered cross-group interference check** to the mechanical validation pipeline so intra-group model overlaps do not mask real clashes.

## Evidence

- [Fusion live-model audit](../fusion-audit-20261128/open-design-audit.json)
- [Fusion component/timeline audit](../fusion-audit-20261128/component-interference-audit.json)
- [Fusion raw interference volumes](../fusion-audit-20261128/interference-volumes.json)
- [Fusion filtered cross-group interference](../fusion-audit-20261128/cross-group-interference.json)
- [DRC reports](drc-rev1-main.rpt) · [ERC reports](erc-rev1-main.rpt)
- [Thin release package](../../fabrication/thin-main-first-article/README.md)
- [Rev1 release package](../../fabrication/rev1-20261125-pcb-audit/RELEASE.md)
- [Repository integrity manifest](../../../SHA256SUMS.txt)
- [Current agent handoff](../../../docs/AI_HANDOFF.md)
- [Hardware index](../../README.md)
