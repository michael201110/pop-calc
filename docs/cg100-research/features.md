# Casio fx-CG100 / Graph Math+ / fx-1AU GRAPH — Comprehensive Feature & UX Inventory

**Prepared for:** pop!calc project (research staging document; no repo files modified)
**Date:** 2026-12-14
**Primary source:** *fx-CG100 (Version 2.20) / fx-1AU GRAPH (Version 2.20) Software User's Guide*, EN, SA2608-C, published 8/2026, 310 PDF pages (`fx-CG100_Soft_v220_EN.pdf`).
**Secondary sources:** *fx-CG100 / fx-1AU GRAPH Hardware User's Guide* v2.20 (SA2608-B, 8/2026, 17 pp.); Casio online manual index (v2.20); Casio UK OS-update page; Casio Education fx-CG100 page; TI-Planet update articles (2.10, 2.20); Casio global catalog 2026 / intl product page; e-Gadget overview; Calculator Culture review transcript; cgdoom-cg100 `docs/PLATFORM.md` (verified hardware/OS/keymap reverse-engineering notes).

## How to read the citations

| Tag | Meaning |
|---|---|
| `(p. N)` | PDF page N of the **Software User's Guide v2.20 EN**. Printed page numbers equal PDF page numbers, so this is also the page printed on the page. |
| `(HW p. N)` | Page N of the Hardware User's Guide v2.20. |
| `[OS-UK]`, `[TP-2.10]`, `[TP-2.20]`, `[PLAT]`, `[EDU]`, etc. | Web/third-party sources listed in §10. |
| **⚠ unverified** | Not confirmed in a primary Casio document; derived from community testing, inference, or single secondary source. Treat with caution. |
| **◆** | Initial/default setting value (the manual uses this diamond convention). |

The v2.20 manual describes operations with **fx-CG100 + Country = International** unless noted; fx-1AU GRAPH screens/arrangement differ (p. 6). Features explicitly marked "fx-CG100 only" in the manual: **Num Ineq app** (p. 122, 246), **3D Graph intersection & relationship tools** (p. 107–108), **Country setting** (p. 15, 252), multiple Exam Modes (p. 255).

---

## 0. Executive summary (what this machine is, in one page)

- **A mid-range colour graphing calculator with a ClassWiz-CW-style keypad and a completely redesigned tab-and-tile UI** that replaces the fx-CG50 / Graph 90+E generation. No F1–F6 soft keys; instead dedicated single-purpose keys (`HOME`, `SETTINGS`, `CATALOG`, `TOOLS`/`…`, `VARIABLE`), `TAB ◀/▶` keys, `PAGE UP/DOWN` "flow" keys, `OK` (d-pad centre) and `EXE` (bottom-right), `AC`, `BACK`, `DEL`, `SHIFT`, `ALPHA` (p. 9–13; [PLAT] §8; [TP-2.20]).
- **20–21 built-in apps** on a tile-grid HOME screen: Calculate, Statistics, Distribution, Spreadsheet, Graph&Table, Dyna Graph, Conic Graphs, 3D Graph, Recursion, Equation, Num Ineq (fx-CG100 only), Python, Base-N, Financial, Geometry, Database, Prob Sim, E-CON5, Memory, System, Exam Mode (21 tiles on fx-CG100, 20 on fx-1AU GRAPH) (online manual index; p. 9).
- **What it deliberately does NOT have:** CAS, Casio Basic, eActivity, Link app, Plot Image, official add-in/SDK support (Prizm SDK `.g3a` add-ins do not run on stock OS), German/Chinese UI languages, and (since 2.00) screen-cloning until 2.10 restored it for *Casio Screen Receiver* only. Its only programming language is a **MicroPython 1.9.4 port** with `math`, `random`, and Casio-specific `matplotlib.pyplot`, `turtle`, `casioplot` (incl. `getkey()`) modules (p. 123–144; [TP-2.10]; [EDU]).
- **OS timeline:** 2.00 (Nov 2024 build; factory 2.00.1 Mar 2025) → **2.10** (17 Dec 2025: E-CON5, Screen Receiver, linear-equation templates, discriminant Δ, auto-parentheses for ×10ˣ, CSV sub-names, Dutch exam mode, Modify zoom) → **2.20** (31 Aug 2026: Dutch UI language, Finance app redesign + new solve-for unknowns, bug/translation fixes) ([TP-2.10]; [TP-2.20]; [OS-UK]).
- **Hardware:** SH7305 SH-4A CPU (same family as fx-CG50), 384×216 RGB565 colour display (panel is 396×224 but OS uses 384×216 [PLAT]), 4×AAA, USB-C (USB 2.0), 2.5 mm port, 225 g, ~61 KB main memory, ~4.5 MB storage ([PLAT]; HW p.15).
- **Designed for exams:** five configurable Exam Modes on fx-CG100 (IB, Netherlands, Portugal, UK, Texas), coloured screen boundary + flashing flag icon, 12-hour auto-exit, USB-unlock, calculator-to-calculator unlock, state backup/restore on entry/exit (p. 255–258).

**Headline lesson for pop!calc:** the CG100's biggest improvements over the CG50 are *UI-systemic*, not mathematical: one canonical `TOOLS`/`SETTINGS`/`CATALOG`/`VARIABLE`/`HOME` vocabulary across every app (p. 11–12), visible tabs, numbered "option numbers" on every menu/popup, a FORMAT toggle next to EXE, EXE-to-reuse on history, and a persistent status bar. Its biggest *usability regressions* (per reviews) are: unit conversion buried in repeated CATALOG popups, Spreadsheet cell editing only via TOOLS, only 2 tab labels visible at once, less storage, and loss of Casio Basic/add-ins. Section 9 distils this into a pop!calc implementation checklist.

---

## 1. Product, versions and hardware

### 1.1 Models and naming

| Model | Markets / notes | Software reference | Manual coverage |
|---|---|---|---|
| **fx-CG100** (sold in US as "ClassWiz Color Graph", "ClassWiz CG") | Global incl. US, UK, Portugal, rest of world; replaced fx-CG50 from back-to-school 2025 in US/UK; also Japan ("CLASSWIZ CG-fx-CG100") | `CY876` [TP-2.20] | Full manual; extra features: Num Ineq, Country setting, 5 Exam Modes, 3D intersection/relationship |
| **fx-1AU GRAPH** | Australia (Shriro), replaced fx-CG50AU from 2025; key secondary labels printed **blue/red** instead of **green/orange** (p. 7) | `CY877` [TP-2.20] | Same manual except: no Num Ineq (p. 122), no Country setting, single IB-style Exam Mode (p. 259–261), key colours differ |
| **Graph Math+** (France; "Graph 90+E successor") | Launched for back-to-school 2024 in France (first model of the generation); key labels green/orange like fx-CG100; single French exam mode derived from IB | `CY875` [TP-2.20] | Separate French manual; not covered by this EN manual |

All three share one OS image family/updater ("Mise à jour 2.20 pour Graph Math+, fx-CG100 et fx-1AU Graph") [TP-2.20]. Country zoning is baked into the OS suffix (§1.2). The manual's title is "fx-CG100 (Version 2.20) / fx-1AU GRAPH (Version 2.20) Software User's Guide" (p. 1).

### 1.2 OS versions, dates, changes and numbering semantics

#### Release timeline

| Displayed OS | Internal build | Dates | Key content / notes | Source |
|---|---|---|---|---|
| 1.00.x (Graph Math+ launch) | `01.00.0000` ⚠ | 2024 (France) | First Graph Math+ release; add-in API v1 ⚠ | [PLAT] §5 |
| **2.00** | `02.00.0000`; shown `02.00.0202` (Intl) / `02.00.2202` (FR) / `02.00.1202` (AU, fx-1AU quick-start) | Update 2.00.0 compiled **29 Nov 2024**; factory preinstall **2.00.1** compiled **26 Mar 2025** | Launch OS for CG100 generation; Dec 2024 2.00 release significantly polished the new UI [TP-2.10] | [TP-2.10]; fx-1AU Quick Start Guide footer |
| **2.10** | `02.10.0000`; shown `2.10.0202` Intl, `2.10.1202` AU, `2.10.2202` FR/etc. | Released **17 Dec 2025**; compiled **11 Dec 2025** | See change list below | [TP-2.10]; [PLAT] §5 |
| **2.20** | `02.20.0000`; shown `2.20.0202` Intl, `2.20.1202` AU, `2.20.2202` FR | Pushed **30–31 Aug 2026**; compiled **8 Jul 2026** | Dutch UI, Finance redesign + new unknowns, fixes | [TP-2.20]; [PLAT] §5 |

Boot code (`DateA`) was **not** updated by the OS updater: early units carry a boot compiled 6 Jan 2017 (shared lineage with CG50/Graph 90+E); units produced from Mar 2025 carry a new boot (`2025.0304.1404`) paired with a **new LCD controller** (ID 0x32/0x52 vs. old Renesas R61524) [TP-2.10]; [TP-2.20]; [PLAT] §7. This matters for add-in/tooling compatibility, not for user features.

#### Version numbering semantics

Casio's Settings app shows a four-part suffix, e.g. **2.20.2202** (FX-CG100 France) or **2.20.0202** (international fx-CG100) [TP-2.20]:

| Digit position (in `2.20.2202`) | Meaning |
|---|---|
| `2.20` | User-facing OS version |
| thousands digit (`2`) | **Country/zone**: 0 = International, 1 = Australia, 2 = France, 3 = North America, 4 = China, 5 = Singapore [TP-2.20] |
| hundreds digit (`2`) | **Capability**: natural-display + exact-calculation ("QPiRac"-class) engine present [TP-2.20] |
| tens digit (`0`) | Build/revision number (0 for 2.20.0) [TP-2.20] |
| ones digit (`2`) | Not explained in the TI-Planet teardown (constant across observed units) ⚠ unverified |

Hidden **self-diagnostic** entry (community-documented): power OFF → hold `×10ˣ` + `AC` (TI-Planet 2.20 says `×10ˣ` and `AC`; the 2.10 article says `HOME` + `×10ˣ` + `AC`) → press `ON` → type `SETTINGS` → `9`; shows software reference (`CY876` on fx-CG100, `CY875` Graph Math+, `CY877` fx-1AU GRAPH), `DateO` (OS build date), `DateA` (boot build date) [TP-2.10]; [TP-2.20]. ⚠ Exact chord slightly inconsistent between the two articles.

#### OS 2.10 change list (Dec 2025)

| # | Change | Manual evidence in v2.20 |
|---|---|---|
| 1 | **Linear equation templates** in Graph&Table: implicit Cartesian `ax + by + c = 0` and point–slope `y − y1 = m(x − x1)` (TOOLS > [Linear Equation (templates)]) | p. 79–80; [OS-UK]; [TP-2.10] |
| 2 | **Modify mode improvements**: Zoom with `+`/`−` keys and extra options in Tools (Graph&Table, Conic Graphs) | [OS-UK]; manual Modify sections p. 87–88, 99 do not spell out the zoom keys in text |
| 3 | **Equation app**: for quadratics the **discriminant (Δ)** is also displayed on Result tab (and may show `ERROR` for extreme coefficients) | p. 120 |
| 4 | **E-CON5 app** added (CMA CLAB data-logger controller; replaces E-CON4 which also supported Casio EA-200) | p. 200–245; [TP-2.10] |
| 5 | **CSV "Import Sub Name"** setting (include/exclude List Editor SUB row on CSV import/export) | p. 253, 297–298 |
| 6 | **Automatic parentheses with the scientific-notation (×10ˣ) key** when set to line-notation mode (2nd Sci Notation option); same parenthesis behaviour regardless of UI language; French menu relabelled | p. 21, 271, 300; [TP-2.10] |
| 7 | **Screen Receiver support restored** — USB "Select Connection Mode" gains *Screen Receiver*; clones screen to Casio Screen Receiver 3.02 (Win) / 3.03a (Mac); does **not** work with Casio projectors; incompatible with file deletion while active ("Screen Receiver Mode!" error) | [TP-2.10]; [TP-2.20]; error text p. 243, 307 |
| 8 | **New Exam Mode: "The Netherlands"** (yellow boundary, N flag; disallows exact √/π results; others per fx-CG50 analogue ⚠) | p. 255–256; [TP-2.10] |
| 9 | Database/translation fixes (French Lawrencium spelling; "Atomic & Nuclear" category name; ε0 wording) | [TP-2.10] |
| 10 | Truncated pop-ups fixed (Equation Solver "Can't Solve!" message, Python "storage memory almost full" message) | [TP-2.10] |
| 11 | CATALOG probability entries: infix `P`/`C` annotated (French shows `nPk`/`nCk`) | [TP-2.10] |

#### OS 2.20 change list (Aug 2026)

| # | Change | Notes |
|---|---|---|
| 1 | **Dutch UI language** added as 6th language (previously EN/ES/FR/IT/PT); applies to Graph Math+, fx-CG100, fx-1AU GRAPH | [TP-2.20]; manual p. 252 invokes Language menu (list not enumerated in text) |
| 2 | **Finance app UI redesigned**: Result tab removed (previously 4 tabs → now Finance / Setup / Graph; Setup now lists both inputs and unknowns); problem type line becomes an active selector (◀/▶ cycles problem types); unknown line switches with ◀/▶ (old popup still reachable from TOOLS); TOOLS adds direct "problem type" chooser; variables that can only be unknowns cannot be typed | [TP-2.20]; manual pp. 148–152 reflects the merged Setup-with-results flow (no separate Results tab; Table tab exists for Depreciation) |
| 3 | **New solvable unknowns**: Depreciation → depreciation rate; Bond Calculation → accrued interest (INT) and dirty price (CST) | [TP-2.20]; manual p. 151–152 lists I% (Depreciation Rate), INT, CST |
| 4 | Self-diagnostic reports `2.20.<zone>202`, build date 8 Jul 2026 | [TP-2.20] |
| 5 | Manual SA2608-C (8/2026) is the v2.20 documentation baseline for everything in this document | p. 1 |

#### Upgrade mechanics & caveats

- Updates run from PC/Mac with the Casio OS updater over **USB-C**; turn calculator OFF, connect to a direct USB port, choose **OS Update** on the *Select Connection Mode* dialog, calculator shows "Receiving…" then "Updating…" (10–15 min); "Update Complete" → calculator restarts and may ask for initial setup again [OS-UK]; (p. 263).
- **Updating deletes all Main Memory data** [OS-UK]; Storage Memory files are preserved (updater only touches OS; Main Memory can be backed up to Storage with `BACKUP.g4m` first, p. 247).
- Failed update → "OS ERROR" recovery screen; press RESTART on back, rerun updater (detects recovery mode) [OS-UK].
- Any Casio OS update removes unofficial MPM jailbreak; downgrade to 2.00 works only on old-display units [PLAT] §9. ⚠ community fact.

### 1.3 Country setting (fx-CG100 only)

System app → [Country]: **International◆, Portugal, United Kingdom, United States** (p. 252). Effects (p. 252):

1. **HOME screen app icon arrangement** (order/possibly visibility).
2. **CATALOG menu configuration and content**: category display order, items in each category and their order (the `All` category has the same items regardless of model/country, p. 274).
3. **Exam Modes selectable** in Exam Mode app and their order: International → all five (IB, The Netherlands, Portugal, United Kingdom, Texas); any other Country → only IB + that country's own mode (p. 255).

The fx-1AU GRAPH has no Country setting; the manual notes screens/arrangement may differ on it (p. 6). ⚠ Precise per-country HOME orderings and catalog differences are shown only as screenshots in the manual/TI-Planet gallery; not transcribed here. Example known difference: in 2.10 TI-Planet shows the Country-dependent Exam Mode subsets (Portugal → IB+Portugal; UK → IB+UK; US → IB+Texas; International → all; [TP-2.10]).

### 1.4 Languages

- UI display languages in 2.20: **six** — English, Spanish, French, Italian, Portuguese, **Dutch** (added in 2.20). Earlier surveys of the 2.00 system image show pop-ups in EN/FR/ES/IT/PT; Dutch exam mode existed in 2.10 without a Dutch UI, which 2.20 fixed [TP-2.10]; [TP-2.20]. ⚠ Exact list of the other five inferred from those sources; the manual text only says "select the display language" (p. 252).
- Languages removed relative to fx-CG50/Graph 90+E: German, Chinese (and installable Russian) [TP-2.10].
- Language is chosen on first boot / after `Initialize All` / after RESTART (HW p. 8; p. 251) and can be changed live in System → Language (p. 252). Language affects element names and context blurbs in Database (p. 189; [TP-2.10]).

### 1.5 Hardware and specifications

| Item | Specification | Source |
|---|---|---|
| Display | **384 × 216 dots** dot-matrix, **16-bit colour** backlit LCD; 21 × 8 character capacity (large font grid); panel is 396×224 RGB565 but OS addresses 384×216; new LCD controller on units built from Mar 2025; Python drawing screen is 384×192 pixels (casioplot coords 0–383 × 0–191); turtle coordinate space x ∈ [−192, 191], y ∈ [−95, 96] | [CASIO-INTL]; HW p.15; [EGADGET]; [PLAT] §7; p. 141, 134 |
| Keyboard | ~50 plastic keys (gint matrix: 10 rows × up to 6 cols), rounded ClassWiz-CW keycaps; SHIFT + ALPHA modifiers; 4 arrow keys + OK + TAB ◀/▶ + PAGE UP/DOWN; dedicated ON, HOME, SETTINGS, BACK, VARIABLE, CATALOG, TOOLS, AC, DEL, EXE, FORMAT, ×10ˣ | [PLAT] §8; [EDU]; [TP-2.20] |
| CPU / RAM / flash | SH7305 SH-4A (SH4AL-DSP, big-endian, no FPU), 8 MiB SDRAM (same class as fx-CG50), 32 MiB NOR flash; OS uses first 2 MiB RAM ⚠ [PLAT, community-verified] | [PLAT] §2 |
| Main memory | **61,000 bytes / ~61 KB** (Casio catalog & [EGADGET]; `61,440 bytes` reported by [EDDIE]). Memory app displays groups: ALPHA MEM, CONICS, DIST, DYNA MEM, EQUATION, FINANCE, LISTFILE/LIST n/LISTFILE n, MAT_VCT, NUMINEQ, RECURSION, SETUP, STAT, SYSTEM, S-SHEET, TABLE, Y=DATA, 3DGRAPH, DBASE, E-CON5, GEOM, PROBSIM | p. 246–247; [CASIO-CATALOG]; [EGADGET]; [EDDIE] |
| Storage memory | **4.5 MB max** (Hardware guide p. 15); ~4.7–4.8 MB decimal reported (4,793,072 bytes [PLAT]/[EDDIE]) | HW p. 15 |
| Power | **4 × AAA** (LR03/AM4 alkaline or Ni-MH: Duracell/Energizer rechargeable or Panasonic eneloop); 0.6 W; software Battery Settings must match battery type (Alkaline◆? / Ni-MH) | HW p. 11, 15; p. 253 |
| Battery life | Alkaline: **170 h** typical cycle / 300 h continuous-cursor-on-Calculate / 1 year off; Ni-MH: 100 h / 180 h (reference). Battery icon with 3 levels + dead in top-left corner | HW p. 15–16, 10 |
| Auto power off | **10 min or 60 min** (Power Properties); backlight illumination **30 s / 1 min / 3 min**; on auto-power-off main memory is retained for ~60 min, after that RAM content cleared (Storage unchanged) | HW p. 13; p. 252–253 |
| Dimensions / weight | **18.6 mm (H) × 88 mm (W) × 187.5 mm (D)**; **225 g** incl. batteries; ambient 0–40 °C | HW p. 15 |
| Ports | **USB 2.0 Type-C** (data + OS update + USB Flash drive + Screen Receiver) and **2.5 mm port** (E-CON5 CLAB cable; exam-mode unlock cable; *not* a data-transfer Link port) | HW p. 15; p. 200, 257–258; [TP-2.10] |
| Reset | **RESTART** button on back (pinhole); requires re-running the 5-step setup wizard afterwards (data retained except unfinalised edits) | p. 15; HW p. 14 |
| Other | Snap-on hard cover; four rubber feet; calculator ID (8-char) shown on Get Started screen; User Name/Organization (19 chars each) shown at power-off | HW p. 6; p. 8, 254; [CASIO-EDU]; Calculator Culture review |
| Arithmetic precision | 10+2 digit display (10-digit mantissa + 2-digit exponent); 15-digit internal operations; calculation range ±1×10⁻⁹⁹ to ±9.999999999×10⁹⁹ and 0; Norm1◆/Norm2; 28 alpha variables (A–Z, r, θ) | HW p. 15; p. 270, 307; [CASIO-CATALOG] |
| 3-pin / 2.5 mm link | Manual describes the port only for **E-CON5** (CLAB, p. 200) and **exam-mode unlock between two calculators** (p. 258). No data-transfer/Link app exists on this generation (Link app removed vs CG50) [TP-2.10]; [HPFORUM]. ⚠ Casio Education US markets it as "3-pin data connector (cable not included)" [CASIO-EDU-US] but no user-facing transfer function via that port is documented. | p. 258; [TP-2.10] |

### 1.6 Platform, software scope, and explicitly absent features

| Capability | Status on fx-CG100 generation | Evidence |
|---|---|---|
| **CAS** | **None.** Casio Education: "does not include a Computer Algebra System (C.A.S.)". "Exact" in this machine = natural textbook display + exact fraction/π/√ (QPiRac-style) rewriting and numeric solvers, not symbolic algebra. | [CASIO-EDU]; p. 19–20, 120, 275 |
| **Casio Basic** | **Removed.** Only Python (MicroPython) remains as programming environment. | [TP-2.10]; [YT-CALC-CULTURE] transcript |
| **Python** | MicroPython **1.9.4** adapted port ("does not support all functions/commands/modules of MicroPython"); per file **300 lines × 255 chars**; Shell input 255 chars, output 509 chars/line, history 200 lines; storage in Storage Memory (except Exam Mode → Main Memory, 5-char lowercase filenames) | p. 123–127, 255 |
| **Add-ins / SDK / MPM** | No official add-in support; Prizm-SDK `.g3a` add-ins do not run; no SDK is offered for this generation. Unofficial **MPM** jailbreak existed on 2.00; 2.10/2.20 block old MPM, and a private patched loader (`casio-mpm-220`) works on 2.20 ⚠ community; any OS update removes it and Exam Mode disables it. | [TP-2.10]; [PLAT] §9; [EGADGET] |
| eActivity | Removed | [TP-2.10] |
| Link (calc-to-calc data transfer), Plot Image, E-CON4 | Removed / replaced: E-CON5 (CLAB only, no EA-200), no Plot Image (background image via Graph `Background` setting instead) | [TP-2.10]; p. 271 |
| Screen cloning | Only **Casio Screen Receiver** (restored in 2.10); no projector output | [TP-2.10] |
| Built-in offline help | Context help via status bar hints, CATALOG syntax list, `T > [Input Descriptions]` in Distribution, Geometry `Key Help`, Exam Mode Help | p. 56, 187, 255 |

---

## 2. Physical key layout and keyboard grammar

### 2.1 Layout (top to bottom, left to right)

The complete keyboard matrix is documented in the gint reverse-engineering notes ([PLAT] §8, verified against OS keymaps) and matches the manual's key names. Rows below follow the physical arrangement; the d-pad is a centred cluster.

| Zone | Keys | Notes |
|---|---|---|
| **Top row (single-purpose, no SHIFT/ALPHA legends)** | `ON`, `HOME`, `TAB ◀` (prev tab), `▲`, `TAB ▶` (next tab), `PAGE UP` | `HOME` = app grid; TAB keys switch tabs; PAGE UP is a "flow" key (screen-height scroll up) (p. 9–10; [TP-2.20]; Quick Start Guide) |
| **Second row** | `SETTINGS`, `BACK`, `◀`, `OK`, `▶`, `PAGE DOWN` | `OK` = d-pad centre, equivalent to `EXE` for confirming (p. 7); `BACK` cancels/returns (manual prints it as `b`); PAGE DOWN hides/shows tabs on graph too (p. 10) |
| **Third row** | `SHIFT`, `ALPHA`, `VARIABLE`, `▼`, `CATALOG`, `TOOLS` (printed `…`) | All six are cross-app "toolbar" keys (p. 11–12; [TP-2.10]) |
| **Function row** | `X,θ,T`, `▭/▭` (fraction template), `√`, `^`, `x²`, `eˣ` | Primary/secondary/alpha legends on key face (p. 7) |
| **Trig row** | `,` (comma), `sin`, `cos`, `tan`, `(`, `)` | `SHIFT+sin/cos/tan` = sin⁻¹/cos⁻¹/tan⁻¹ (p. 7, 20) |
| **Numeric/ops block** | `7 8 9 DEL` / `4 5 6 × ÷` / `1 2 3 + −` / `0 . ×10ˣ FORMAT EXE` / `AC` | `RESTART` pinhole is on the back, not on the keyboard (p. 15) |

Legend grammar (p. 7):
- **Key top** = primary function.
- **SHIFT** then key = function printed in **green** above-left of the key on fx-CG100/Graph Math+ (**blue** on fx-1AU GRAPH).
- **ALPHA** then key = character/symbol printed in **orange** above-right on fx-CG100/Graph Math+ (**red** on fx-1AU GRAPH); letters A–Z, `r`, `θ`, space, quotation mark (p. 11).
- Manual notation examples: `j` = SHIFT, `P` = ALPHA, `s` = SHIFT, `h` = HOME, `O` = OK, `E`/`q` = EXE, `a` = AC, `b` = BACK, `I` = DEL, `S` = SETTINGS, `C` = CATALOG, `T` = TOOLS, `V` = VARIABLE, `F` (and `n`) = FORMAT, `d/u/l/r` = cursor keys, `<`/`>` = TAB left/right, `U`/`D` = PAGE UP/DOWN, `+`/`−` = zoom in/out in graph windows, `0` = Geometry Key Help, `/` = Undo in Geometry, `X` = Move tool in Geometry (p. 7, 43, 163, 165, 187).

### 2.2 Dedicated keys: behaviours

| Key | Behaviour |
|---|---|
| `HOME` | Returns to the HOME app grid from anywhere (p. 9). In Geometry/other apps it aborts current tool. On HOME, **SETTINGS** opens the *Get Started* QR/ID screen (p. 8). ⚠ Long-press behaviour not documented in the manual (pop!calc uses long-HOME for key diagnostics; Casio manual does not describe a long-press). |
| `SETTINGS` | Opens the **Settings menu for the current app** (common + app-specific items), with On/Off toggles switched by OK (p. 11–12). |
| `CATALOG` | Opens the full function/command list, category-grouped, with `All` alphabetical list and `History (Pin …)` (p. 12, 273). Replaced by app-specific catalog in **Python** and **Base-N** (p. 12). |
| `TOOLS` (`…`) | Contextual menu of operations for the current app / tab / highlighted line; when `…` appears at the right edge of a highlighted menu item, TOOLS contains extra options for that line (p. 12). This is the replacement for the old CG50 F1–F6 soft menu ([TP-2.10]). |
| `VARIABLE` | Variable menu: `[Alpha]`, `[Function]`, `[Vector]`, `[Matrix]`, `[List]`; each entry previews the variable's current contents in linear form (p. 12). In Geometry it opens/controls the Measurement Box (p. 163, 174); in Python Editor/Shell it lists user-defined globals/functions (p. 126); in 3D Graph? (not documented). |
| `FORMAT` | Default: each press **toggles** result between standard form (fraction/π/√) and decimal; `SHIFT+FORMAT` opens the Format menu. Setting `FORMAT Key` can swap roles: `Decimal◆ (Toggle)` vs `Format Menu (Menu)` (p. 17–18, 272). Also applies to Spreadsheet cell detail display (p. 18). Praised as a key improvement over fx-991CW/fx-CG50 (Calculator Culture review). |
| `SHIFT` / `ALPHA` | One-shot modifiers; `SHIFT`+`ALPHA` (`sP(Q)`) latches **alpha-lock** (status-bar indicator); press `ALPHA` alone to unlock (p. 11). In Python Editor, entering the app auto-enables **lowercase alpha-lock**; `ALPHA` cycles lowercase → uppercase (alpha-lock) → off (p. 11, 124). |
| `EXE` / `OK` | Interchangeable "execute/confirm" keys (p. 7). Convention: `OK` for selecting/applying settings, `EXE` for executing calculations. Both also advance/paste/confirm dialogs. On Calculate, `EXE` on a history result copies it for reuse (Calculator Culture review; p. 17). |
| `AC` (`a`) | Clear current input; clear all Calculation-tab content when cursor is at far left of an empty line (p. 16); **cancels running calculations** (spinner, p. 7), interrupts Dyna graphs (p. 93), aborts E-CON5 measurement (p. 204), stops Python scripts from the drawing screen (p. 142), aborts 3D auto-rotate (p. 109); deselects tools/objects; second `AC` clears Geometry drawing (p. 166). In Financial, `AC` while a row highlighted resets axis min/max defaults (p. 228). |
| `BACK` (`b`) | Cancel / exit one level; closes dialogs, tools, popups, modes; returns to previous tab/Screen (p. 8, 13, 22, 82). |
| `DEL` (`I`) | Delete highlighted function/object/line; ignored during Sketch Text entry (p. 81, 89, 166). |
| `TAB ◀` / `TAB ▶` (`<` / `>`) | Move to previous / next tab; in one-way apps stop at ends; in cyclical apps wrap (p. 9–10). Also used to confirm/advance setup steps (e.g., "press >" to run/see results). |
| `PAGE UP` / `PAGE DOWN` (`U`/`D`) | Scroll a screenful up/down in lists/menus (Quick Start Guide); on Graph tabs **PAGE DOWN hides tabs** to enlarge the graph and PAGE UP restores them when the hidden-tab indicator is shown (p. 10, 82); in 3D Graph switch between multiple 3D graphs (p. 109), move cross-section along an axis (p. 107), switch A-X/A-Y/A-Z graph in E-CON5 (p. 205), switch graphs in E-CON5/3D (p. 228). Community note: first press jumps selection to top/bottom of current page, subsequent presses flip page (hpmuseum forum). |
| Cursor keys | Move cursor/highlight; pan graphs; move Geometry pointer; in graph windows left/right change Modify coefficients (p. 87). |
| `+` / `−` | Zoom in/out in graph windows (p. 43, 82, 105) and Geometry view (p. 170); also zoom in Periodic Table (`+`/`−`/`TAB ◀`/`TAB ▶`, p. 190). |
| `×10ˣ` | Contextual: inserts ×10^ template depending on `S > [×10ˣ Key]`: `Power` (= `/10^`), `Sci Notation` exponential token, or `Sci Notation` linear function with auto-parentheses (default) (p. 21, 271, 300). `SHIFT+×10ˣ` = screen capture (p. 14). |
| `ON` | Power on. Power off is `SHIFT`+`AC` (manual notation `sa(OFF)`, HW p. 12). |

### 2.3 Keyboard grammar observations (for emulation/familiarity)

- No `MENU`, `OPTN`, `EXIT`, or `F1–F6` keys exist ([PLAT] §8). Everything is reached via the six toolbar keys + TOOLS.
- The layout is intentionally inherited from ClassWiz scientific models (fx-991CW/fx-991CW+), so the top block is identical to scientific calculators; reviewers note the payoff is a gentler transition, the cost is more keystrokes for soft-menu-native CG50 users ([EDU]; [TP-2.20]).
- Number/letter **option numbers** in popups mean the numeric keypad doubles as a hot-key pad: e.g., `S` then `2` `2` selects Complex Mode a+bi without navigating (p. 13). This is the CG100's chief speed mitigation for popup menus.
- `SHIFT+0`/`SHIFT+.` are the clipboard chord ($ and %), `SHIFT+×10ˣ` is screenshot (&), `SHIFT+ALPHA` is alpha-lock (Q), `SHIFT+FORMAT` is the Format menu, `SHIFT+ENTER` (`sE(J)`) forces decimal result (p. 18), `SHIFT+−` is negative sign, `SHIFT++` is sexagesimal °′″ entry (hpmuseum forum; manual p. 21 shows `rs+(K)` for the DMS symbol).

---

## 3. Global UI model

### 3.1 HOME screen (app grid)

- Appears after first-run setup and whenever `HOME` is pressed; shows installed app icons in a grid with the app name under the highlighted tile; selected by cursors + `OK`, or by a **shortcut key printed in the icon's upper-right corner** (e.g. `1` shown → press `1`; `A` shown → press `ALPHA`+letter key) (p. 9).
- International order (21 tiles on fx-CG100; Exam Mode tile is platform/country-specific) (online manual index; p. 2–4 TOC):

| # | App | Notes |
|---|---|---|
| 1 | Calculate | General maths (tabs: Calculation, Vector, Matrix) |
| 2 | Statistics | List editor, stats, graphs, tests, intervals |
| 3 | Distribution | 8 distributions, one-way tabs |
| 4 | Spreadsheet | 999×26 cells, stats, graphs |
| 5 | Graph&Table | 2D function/inequality graphing + table |
| 6 | Dyna Graph | Animated coefficient variation |
| 7 | Conic Graphs | Built-in conic templates |
| 8 | 3D Graph | 3D templates + functions |
| 9 | Recursion | Sequences, tables, web/phase graphs |
| 10 | Equation | Simultaneous, polynomial, Solver |
| 11 | Num Ineq | *fx-CG100 only* — numeric inequalities (deg 2–4) |
| 12 | Python | MicroPython editor + shell |
| 13 | Base-N | Hex/Dec/Oct/Bin + bitwise |
| 14 | Financial | Financial calculation modes + graphs |
| 15 | Geometry | Dynamic geometry, measurement, animation |
| 16 | Database | Periodic table + physical constants |
| 17 | Prob Sim | 6 probability simulations |
| 18 | E-CON5 | CLAB data-logger controller |
| 19 | Memory | Main Memory / Storage Memory manager |
| 20 | System | Reset, Version/OS update, Language, Country, Display, Power, Battery, CSV, Capture, User Name |
| 21 | Exam Mode | fx-CG100: 5 modes; fx-1AU GRAPH: single mode |

- The order/arrangement can differ by **Country** setting (p. 252); on fx-1AU GRAPH, Num Ineq is absent (20 tiles). Pre-2.10 there were 20 tiles on fx-CG100 as well; OS 2.10 added **E-CON5** (making 21 on fx-CG100, still 20 on fx-1AU GRAPH) [TP-2.10]. (The "20 apps" figure commonly quoted for the CG100 therefore reflects OS 2.00–2.05 / fx-1AU GRAPH.)
- **Get Started**: while HOME is showing, press `SETTINGS` (`S`) → QR code linking to `https://wes.casio.com/calc/cg/` (WES "Get Started" page: guides etc.) + 8-character **Calculator ID**; `◀`/`▶` adjust screen brightness (shared with System → Display Settings); `BACK` returns (p. 8).

### 3.2 Application screen anatomy and status bar

Each app screen = **status bar** (top) + **app window** + optional **tab strip** (bottom) (p. 9).

Status-bar contents (p. 9): battery level icon (top-left, 3 levels/dead, HW p. 10), current settings (angle mode, display/format indicators), current statuses, and **contextual help messages** for the highlighted item. Specific indicators documented across the manual:

| Indicator | Meaning | Page |
|---|---|---|
| `A` (alpha) / alpha-lock variant / lowercase-lock variant | Single alpha character armed / alpha-lock on / Python auto lowercase alpha-lock | p. 11, 124 |
| Clipboard-range marker (`$`-style) | Selection for copy/cut in progress (until OK) | p. 11 |
| Hidden-tab indicator | Tabs hidden but restorable with `PAGE UP` | p. 10, 82 |
| Busy spinner (rotating icon, upper right) | Internal calculation in progress; `AC` interrupts | p. 7 |
| Capture flash / "Capt01" | Screenshot taken or blocked (crossed icon) | p. 14 |
| `[OK]: Paste`, `[OK]: Enter this cell's ref`, `[←][→]: Select Figure` | Modal prompt hints | p. 63, 65, 181 |
| "TOOLS: Choose Fit Function" | E-CON5 prompt | p. 227 |
| Exam-mode icon (flashing flag) + coloured screen boundary | Exam Mode active; icon flash slows after ~15 min | p. 256 |
| Low battery warning | Replace batteries immediately | p. 15 |
| Row tool icons (3D graph, E-CON5, etc.) | Active tool/pointer mode, or sensor auto/manual status | p. 160, 208 |

- **Wizard/step hint lines** appear as the "first line" of Setup tabs (e.g., Statistics, Graph&Table Function tab, E-CON5 top screen) and pressing `OK` on them opens the app's setup chooser; `PAGE UP` returns highlight to the first line (p. 31, 78, 112).

### 3.3 Tabs model

- Active tab = **white** label; inactive tab(s) = **black** label; up to **two** tab labels visible at once (active + next or previous), with `◀`/`▶` arrow chevrons at the ends of the strip when more tabs exist in that direction (p. 9–10; [TP-2.20] notes the limit of 2 labels hides affordances in 3+ tab apps).
- **One-way type**: start tab → end tab; `▶` advances, `◀` goes back, stops at ends (e.g., Distribution: Select → Setup → Results) (p. 9–10).
- **Cyclical type**: `▶`/`◀` wrap around (e.g., Graph&Table Function → Graph → Table → Function; Python Editor ↔ Shell; Calculation ↔ Vector ↔ Matrix; E-CON5 Preparation ↔ Analysis) (p. 10).
- Advancing with `▶` often also *executes* the step ("press > or highlight ✔ and press OK" — e.g., draw graph, compute results, run script) (p. 31, 56, 77, 123).
- **Hiding tabs on graphs**: `PAGE DOWN` (or OK/AC/any key; also automatic during graph analysis) hides the tab strip and expands the graph window; the status bar shows the hidden-tab indicator; `PAGE UP` restores. Not available in E-CON5; not restorable while an analysis function is executing (no indicator) (p. 10, 82).
- **In-place window switching**: Table-with-Graph split view uses `T > [Switch Active Window]` toggling cursor between table and graph panes (p. 91, 118); E-CON5 uses `PAGE UP/DOWN` to cycle graphs (p. 228); 3D uses `PAGE UP/DOWN` to cycle 3D graphs (p. 109).

### 3.4 Menus, dialogs and "option numbers"

- Two selection methods: highlight + `OK`, or press the **option number/letter** shown left of the item (p. 12–13).
- Option numbers: digits `1–9`, `0`; letters `A–L` via the corresponding key directly (no `ALPHA`), `M–Z` via `ALPHA` + `7`…`0` keys (manual p. 13).
- **Option numbers work even when the menu/dialog is not on screen** (quick-select "blind" shortcuts, e.g., `S 2 2` while the Settings menu is open) (p. 13).
- Option numbers are **dimmed/disabled** when the highlighted setting requires direct numeric input, because pressing digits then opens that item's input dialog (p. 14).
- `S > [Show Option Numbers]` (default **On**) hides numbers when Off, but blind option-number entry still works (p. 13, 272).
- Dialogs: confirmation dialogs with `[OK]/[Cancel]`; input dialogs pre-focused; `TOOLS` can remain meaningful inside some dialogs (e.g., Spreadsheet Grab + Jump, p. 65).
- `SHIFT`+menu key extras: `SHIFT+CATALOG`? not documented; app-specific SHIFT combos exist via key legends only.

### 3.5 The five "frequently used app menus" (p. 11–12)

| Key | Menu | Contents / behaviour |
|---|---|---|
| `S` | **Settings** | App-specific + common settings; toggles (On/Off switches at right of item, press OK to toggle); items may open option lists or numeric dialogs (p. 11). Full tree in §6. |
| `V` | **Variable** | Submenus `[Alpha]`, `[Function]`, `[Vector]`, `[Matrix]`, `[List]`; each item shows the variable's stored contents in line form (p. 12). Contents vary by app (Function → y1…; Python → user globals; Geometry → measurement box toggle). |
| `C` | **Catalog** | Comprehensive list of functions, commands, **app variables** ("Variable Data": auto-stored input/output of Statistics/Distribution/Table/Recursion/Equation), and symbols; structured as categories + `[All]` (A–Z jump by pressing ALPHA+letter while in All) + `[History (Pin)]`; Python/Base-N have their own catalogs (p. 12, 273). Format: category menus show names with symbolic notation; `All` and `History` show linear input syntax (p. 273). |
| `T` | **Tools** | Operations for the current app/tab/highlighted line; replaces old F-keys (p. 12). |
| `SHIFT+F` | **Format** (when `FORMAT Key` = Decimal◆) or `F` itself (when = Format Menu) | `√π (Standard) ↔ Decimal`, improper ↔ mixed fraction, Sexagesimal, ENG Notation, Reverse ENG Notation (p. 18). |

### 3.6 Input grammar (shared across apps)

- **Natural (textbook) input** vs **linear input**: natural is used for most entry (fractions, √, integrals, matrices in textbook layout); linear syntax is accepted everywhere via templates/linear forms (vectors `[[1,2]]`, matrices `[[1,2][3,4]]`, lists `{1,2,3}`) (p. 10, 24, 27, 29). The fx-CG100 generation **dropped the old "Linear input/output" mode**: only Math (natural) I/O exists (hpmuseum forum).
- **`SHIFT+INS` (`sI(INS)`)**: wraps the previously entered value as the argument of a function typed next (natural input only) (p. 10). In **linear input only**, toggles insert/overwrite mode (cursor shape changes) (p. 11).
- **Alpha input**: `ALPHA` + orange-letter key for a single char; `SHIFT+ALPHA` for alpha-lock; space and `"` available via alpha; other symbols via `CATALOG > [All] > [Symbol]` (p. 11).
- **Copy / cut / paste**: move cursor to start, press `SHIFT+0` (marker in status bar), move to end (either order allowed), press `OK` → choose `[Copy]` or `[Cut]`; move cursor, `SHIFT+.` pastes. Clipboard is shared across apps (p. 11).
- **Answer variables**: `Ans` in Calculate (also auto-inserted when starting a new expression with an operator, or before functions needing a leading argument such as `!`, `nPr`) (p. 16); separate `Vct Ans`, `Mat Ans`, `List Ans` (p. 24, 27, 30); Base-N has its own `Ans` reset on exit (p. 146); `ALPHA+FORMAT` enters `Ans` (p. 16).
- **Calculation history**: Calculate stores **30** expression/result pairs; edit an older line, press `EXE` → recalculates that and all later lines; highlighting a numeric result and pressing `OK` copies it to clipboard, other forms open the Ans window (p. 17); `T > [Delete Line]`, `T > [Delete All]`; changing `√π Result` clears history (p. 17).

### 3.7 Screen capture, system-state behaviours and edge cases

- **Capture**: `SHIFT+×10ˣ` → "Capt01"… "Capt20" flash; saved to Storage Memory folder **`Capt`**; format set by System → `Capture Format`: **Memory (.g4p, default)** or **Bitmap (.bmp)** (16-bit colour) (p. 14, 254).
  - **Failure conditions** (a blocked-capture icon flashes): storage full; all 20 names of chosen format used; low battery; inside Exam Mode (p. 14).
  - `.g4p` = native 16-bit capture usable as graph background (`Background (Graph)`) and Geometry background; `.g3p` = older colour-graph captures (readable as background, previewed in Memory Detail); `.bmp` = 16-bit bitmap for transfer to PC (displayable directly on PC) (p. 14, 168, 248, 250, 271).
  - Captures also show "Capt" folder on the USB calculator drive (p. 263).
- **Busy spinner & cancel**: top-right rotating icon during long calculations (integrals, large matrices/vectors, ≥3-var linear systems / cubic+ equations, sinusoidal/logistic regressions); press `AC` to interrupt without waiting (p. 7). Many app-specific progress states also accept `AC` (Dyna, 3D rotate, E-CON5, Python).
- **Low battery warning**: full-screen warning; turn off and replace immediately; continuing risks auto-power-off and memory loss; data transfer to computer is blocked until batteries are replaced (p. 15; HW p. 10).
- **Error handling**: error dialog names the error type and a one-line explanation; full table of messages with cause/remedy in Appendix (p. 300–307) — summarized in §7. Errors are modal: dismiss with `OK`/`BACK`, cursor returns to editable location where applicable.
- **Out-of-range graph drawing**: "Out of Drawing Range" dialog offering `[View Window]`, `[Auto Zoom]` (2D Graph&Table only), `[Cancel]` (p. 77, 101).
- **Malfunction triage**: ① System > Reset > Settings → ② RESTART button (keeps stored data; unfinished edits lost) → ③ System > Reset > Main Memory → Reset > Initialize All (deletes everything) (p. 14–15).
- **Auto-power-off and memory retention**: after 10/60 min idle power off; memory retained ~60 min after power-off; after that main memory is cleared and the app's initial screen is shown (HW p. 13).
- **Alpha-numeric input in dialogs**: percentage/limit fields accept numbers only; list-number dialogs validate range; overwrite dialogs appear for destructive ops (reset, delete all, overwrite during recall).

---

## 4. Built-in applications in depth

Format per app: **purpose → tabs/windows → menus & templates → capabilities → limits/caveats → settings → version notes**.

### 4.1 Calculate (pp. 16–31)

**Purpose:** general-purpose calculation with real, complex, vector, matrix and list data; natural textbook entry; exact↔decimal display toggling.

| Aspect | Details |
|---|---|
| Tabs (cyclical) | **Calculation** (default) · **Vector** · **Matrix** — `▶` from Calculation shows Vector list; `◀` shows Matrix list (p. 22, 25). History is on the Calculation tab itself (not a separate tab). |
| Entry/results | Cursor at left of input box; `EXE` computes; result right-justified on next line; `AC` clears current input or (at far-left of empty line) all tab contents (p. 16). Results <256 bytes shown inline; vector/matrix/list results ≥256 bytes open a separate **Ans window**; `BACK` returns with "Mat/Vct Result" or "List Result" (p. 24, 27, 30). |
| Ans behaviour | `ALPHA+F` inserts Ans; starting a new line with `/ * + −` auto-inserts `Ans` + operator; `^`/`x²` and functions needing a preceding argument auto-insert `Ans` (p. 16). |
| History | Up to **30** line/result pairs; editable & re-executable (recomputes subsequent lines); `OK` on numeric result copies to clipboard; non-copyable forms open Ans window (vector/matrix/list) or refuse (e.g., `F=4, 1/4` ISimp output); `T > [Delete Line]`, `T > [Delete All]`; changing `√π Result` clears history (p. 17). |
| Format toggling | `FORMAT` toggles standard (fraction/π/√) ↔ decimal; `SHIFT+FORMAT` opens Format menu: `√π (Standard) ↔ Decimal`, improper↔mixed fraction, Sexagesimal, ENG Notation, Reverse ENG Notation; `SHIFT+EXE` forces decimal result; changes also apply to Spreadsheet cell details (p. 17–18). |
| Exactness limits | Fraction shown only if linear form ≤10 digits (improper+fraction separators counted: proper = 3 places, improper = 5); else decimal. √ display ranges: `±a√b, ±d ± a√b, ±(a/b)√c, ±(d±e√f)/…` patterns with `1≤a<100, 1<b<1000, 1≤c<100, 0≤d<100, 0≤e<1000, 1≤f<100` (p. 18–19). `Simplify` setting Auto◆/Manual; `ISimp` manual fraction reduction (p. 272, 275). |
| Scientific functions | All built-in functions enterable via `CATALOG`; direct keys: trig/inverse trig, powers `^`, roots `x√` via `SHIFT` + the power/root key (manual example `sj(G)5r32` → ⁵√32), `log`, log base b via `SHIFT+log` (example `sg(R)2r16` → log₂16), `ln`, `e^x`, π, `×10ˣ`; derivative `d/dx`, `d²/dx²`, integration `∫`, summation `Σ`, `SolveN`, `Solve`, `FMin/FMax`, `Rnd`, `GCD/LCM`, etc. via CATALOG (p. 20, 274–278). |
| `×10ˣ` key | 3 behaviours under `S > [×10ˣ Key]`: Power (like `/10^`), Sci Notation (exp token), Sci Notation (line, default) — the latter auto-adds parentheses around a×10ⁿ products except before a sexagesimal symbol (p. 21, 271, 300). |
| Prime factorization | Integers **2 ≤ n < 10 digits**; `T > [Prime Factorization]` opens a display-only dialog (no edit/copy); closable with `BACK`/`AC`; also works on a highlighted history result (p. 21–22). |
| Complex numbers | `i` via `SHIFT+9`; polar `∠` via `SHIFT+8`; `S > [Complex Mode]`: **Real◆** (imaginary result → `Non-Real ERROR` for real arguments; complex args still computed and shown a+bi), **a+bi**, **r∠θ**; θ display range Degree −180<θ≤180, Radian −π<θ≤π, Gradian −200<θ≤200 (p. 22, 270). Catalog complex functions: Abs, arg, conj, ReP, ImP, `→r∠θ`, `→a+bi` (p. 281–282). |
| Vectors | Variables **Vct A–Z, Vct Ans**; dimension up to **999×1 or 1×999**; template up to 6×1/1×6; linear form `[[a,b,c]]`; element read/write `Vct A[1,2]`; ops `+ −`, scalar ×, dot/cross product, angle, norm, unit vector; Vct→Mat and Mat(1×n or m×1)→Vct assignment; result precision ±1 LSD; too large for Vct Ans → error (p. 22–25). |
| Matrices | Variables **Mat A–Z, Mat Ans**; up to **999×999**; templates 6×6; linear form `[[1,2][3,4]]`; element read/write; `+ − ×`, scalar ×, square/powers, abs, complex entries; inverse, determinant, transpose, identity, row-echelon, reduced row-echelon via CATALOG; ±1 LSD precision (p. 25–28, 279–281). |
| Vector tab | List ops `T > [Dimension]`, `[Delete]`, `[Delete All]`; in input window: Row (Delete/Insert/Add), Column (Delete/Insert/Add), Edit (p. 25). |
| Matrix tab | Same + **CSV** `T > [CSV] > [Load]/[Save As]`; input window row operations `Swap`, `*Row`, `*Row+`, `Row+` (p. 28). |
| Lists | **List 1–26, List Ans**; create via Statistics List Editor, assignment `{1,2,3}→List 1`, or table-column store; element read/write `List 1[2]`; sub-names via `C > [Statistics] > [List] "QTY"`; arithmetic & elementwise ops; list functions in Catalog (Sum, Prod, Cuml, Percent, ΔList, StdDev, Variance, etc.) (p. 28–30, 282–284). |
| Alpha variables | **28**: A–Z, r, θ; assignment `value → var` (`SHIFT+X(→)` or `V > [Alpha]`); **batch assignment** to consecutive variables using the `~` symbol from `CATALOG > [All] > [Symbol]` (example: `10→A~F`); using a variable in a formula; assignment also updates `Ans`; `x` key is same as alpha X; stored according to Angle and Complex Mode at save time (p. 19). |
| Function variables | Graph&Table Function-tab functions are usable in Calculate via `V > [Function]` (pick y1); `y1` alone evaluates at current x; linear-equation-template functions cannot be recalled in Calculate (p. 19–20). |
| Unit conversions | Prefix/postfix conversion via `CATALOG > [Unit Conversions] > [category] > [unit]`: e.g., `25.4 [Unit Conversions] > [Length] > [[cm]]` then `[I]` then `[Length] > [[in]]` (p. 30; command list p. 291). **Reviewers rate this the worst unit-conversion UX on any calculator** because each pick requires re-opening CATALOG popups (Calculator Culture review; hpmuseum forum). |
| Settings (Calculate) | Angle (Degree/Radian◆/Gradian), Complex Mode (Real◆/a+bi/r∠θ), Display (Fix0–9, Sci1–10, Norm1◆, Norm2, Engineer Symbol On/Off◆), Fraction Result (improper◆/mixed), √π Result (On◆/Off), Simplify (Auto◆/Manual), ×10ˣ Key (3 options), Show Option Numbers (On◆/Off), FORMAT Key (Decimal◆/Format Menu) (p. 266–272). |

### 4.2 Statistics (pp. 31–54)

**Purpose:** list-based data entry, descriptive statistics, regression models, statistical graphs, hypothesis tests and confidence intervals.

| Aspect | Details |
|---|---|
| Tabs | **List Editor** (start) → **Setup** → **Graph** → **Results** → **Regression Graph**; number/roles vary with the chosen task (p. 31). |
| Task chooser | First line of Setup tab → `[Calculate Summary Statistics]`, `[Draw Statistics Graph]`, `[Hypothesis Test]`, `[Confidence Interval]` (p. 31). |
| Data entry | List Editor: individual cells (values or expressions, `EXE` commits), batch `{1,2,3,4,5}` via `CATALOG > [Statistics] > [{}]`, assign other lists/expressions to a list (e.g., `List 1+2` → List 2) (p. 32). |
| List files | **6 list files (File 1–6) × 26 lists = up to 156 lists**; only current file's 26 lists active; switch via `S > [List File]` (p. 34, 269). |
| Frequencies | Two modes: no frequency (all = 1) or a Freq list; Freq values must be ≥0 (negative → Out of Domain); Freq 0 rows excluded from min/max (p. 32). |
| List Editor tools | Edit cell (`T > [Edit]`), Delete (One Value / One List / All Lists), Insert (new 0 cell), **sub-name** (SUB row, ≤8 chars, 8 displayed; hidden if `S > [Sub Name]` Off), **cell/list colours** (new values default black), **Sort/Jump** (ascending/descending, up to 6 lists sorted simultaneously with a base list; mismatched lengths or duplicate list → error) (p. 33–34). |
| Data layouts | 1-var: XList; 1-var+freq: XList, Freq; 2-var: XList, YList; 2-var+freq: XList, YList, Freq (p. 32). |
| Summary statistics (1-var) | x̄, Σx, Σx², σx, sx, n, minX, Q1, Med, Q3, maxX, Mod, Mod:n, Mod:F (p. 35–36). Q1/Q3 method depends on `S > [Q1Q3 Type]`: Standard◆ (median halves) or OnData (p. 268). |
| Summary statistics (2-var) | x̄, Σx, Σx², σx, sx, n, ȳ, Σy, Σy², σy, sy, Σxy, minX, maxX, minY, maxY (p. 36). |
| Regressions | Linear (ax+b), Linear (a+bx), Med-Med, Quadratic, Cubic, Quartic, Logarithm, Exp (a·e^bx), Exp (a·b^x), Power, Sinusoidal, Logistic; displayed info: coefficients a…e, r, r², MSe (Med-Med: a,b; Sinusoidal: a,b,c,d,MSe; Logistic: a,b,c,MSe) (p. 35–37). |
| After regression | `T > [Save Function]` (to an empty function slot only), `T > [Save Residuals in List]` (to an empty list only); Med-Med stores 3 summary points; all values auto-stored to Variable Data variables (p. 37). |
| 1-var graph types (7) | Box Plot (outliers On/Off, Box/Whisker/OutlierColor, Box Inside fill Area Color incl. Auto = blue below median/yellow above, Paint Style Normal/Lighter), Histogram (Area color cycling 6 colours on Auto, Border incl. Clear, Start/Width dialog), Broken Line, Pie Chart (Display % or Data; slice colours; Border), Bar Graph (Stick Style Length vertical/Horizontal; up to 3 data lists, 2-data must be Data1+Data2), Normal Probability Plot (Mark Type), Normal Density Curve (p. 38–41). Pie chart uses max 20 list rows (p. 39). |
| 2-var graph types | Scatter Plot, xy Line Graph, and each regression graph; Mark Type, Color; regression graphs can be overlaid (multiple) (p. 41–43). |
| Graph setups | **Graph1, Graph2, Graph3** independent setups; default Graph1=Scatter, Graph2/3=None; cannot mix 1-var and 2-var setups; Pie/Bar require only one active setup (p. 44). |
| Graph window ops | Cursor pan; `+`/`−` zoom; Trace (◀▶ along graph; ▲▼ switch graphs; BACK exits); Zoom menu (no Zoom Auto); Sketch (Clear Screen, Plot, Line, Circle, Vertical Line, Horizontal Line, Pen, Text); `T > [Draw Regression Graph]`; `T > [Draw Function]` (overlay Graph&Table functions); `T > [Graph Solve] > [y-Cal]` on regression graphs (input x → pointer + coordinates; OK for new x); `T > [Fade I/O]` for background; `T > [View Window]` (p. 43–44). Pie-chart-only: `T > [%/Data]`, `T > [Save % in List]` (p. 43). |
| View Window | `S > [View Window]` Auto◆ (auto per graph type) / Manual; Pie and test graphs always auto regardless (p. 54, 268). |
| Hypothesis tests | **Z tests**: 1-Sample Z, 2-Sample Z, 1-Proportion Z, 2-Proportion Z. **t tests**: 1-Sample t, 2-Sample t (with Pooled On/Off), Linear Regression t. **χ²**: Goodness-of-Fit, Two-Way. **2-Sample F Test**. **ANOVA**: One-Way / Two-Way (select via `[How Many]` 1/2) (p. 44–48). |
| Test inputs | Data from `[List]` or `[Variable]` (mean, SD, n; SD not needed for Z tests); alt-hypothesis conditions ≠/< />; parameters per table (p. 46–48). |
| Test results | Results tab shows test statistics/p-values (p, z, t, χ², F, p̂, p1, p2, df, a, b) plus sample summary stats; ANOVA displayed as textbook table (df, ss, ms, F, P; rows A, B, AB, ERR), scrollable; `T > [Save Result in List]` (ANOVA saves 5 lists starting at chosen number 1–22); Linear Regression t also offers Save Function / Save Residuals (p. 49–50). |
| Test graph | `T > [Calculate P Value]`, `[Calculate Z/T/CHI/F Value]` (cross pointer; ◀▶ between two tails); values stored in Z/T/C/F and P alpha variables; Two-Way ANOVA → Interaction Plot + Trace (stores last factor-A condition to A and mean to M) (p. 50–51). |
| Confidence intervals | Z intervals: 1-Sample Z, 2-Sample Z, 1-Proportion Z, 2-Proportion Z. t intervals: 1-Sample t, 2-Sample t (Pooled). Input `C-Level` 0–1 (e.g. 0.95/0.99); outputs Lower, Upper, df, p̂/p1/p2 + summary stats; `T > [Save Result in List]` (empty list only) (p. 51–53). |
| Settings | Angle, Complex Mode? (common), `View Window` Auto◆/Manual, `Q1Q3 Type` Standard◆/OnData, `Sub Name` On◆/Off, `List File` File1◆–File6 + Graph items (p. 268–269). |
| Limits/errors | Freq list with negative → Out of Domain; Pie (max 20 rows); all-zero Freq list → Not Enough Elements; Dimension ERROR for mismatched bar data; Condition ERROR if Data2=None but Data3 set (p. 39, 307). |

### 4.3 Distribution (pp. 55–58)

**Purpose:** probability distribution calculations with editable, inverse-capable results, shared with Calculate via `CATALOG > [Distribution]` functions (p. 55, 285–288).

| Aspect | Details |
|---|---|
| Tabs (one-way) | **Select** → **Setup** → **Results** (p. 55). |
| Distributions | **Discrete:** Binomial, Poisson, Geometric, Hypergeometric. **Continuous:** Normal, Student-t, χ², F (p. 55). |
| Tail modes | `≤ x` cumulative, `Lower ≤ X ≤ Upper`, `≥ x`, `= x` (discrete only) (p. 55, 57). |
| Data modes | `[Variable]` single x/Lower/Upper, or `[List]` (List / L.List / U.List; chosen via embedded List Editor or Select List) (p. 55–57). |
| Parameters | Common: x / Lower / Upper / lists. Binomial: Numtrial, p; Normal: μ, σ, DisplayZ On/Off (Z-scores, computes as μ=0,σ=1); Poisson: λ; Geometric: p; Hypergeometric: n, M, N; Student-t: df; χ²: df; F: n:df, d:df. `Color` selectable (Variable mode) (p. 56). |
| Results tab | Shows probability result expression `P(X≤x)=p` etc.; edit x / Lower / Upper → recompute; edit p → **inverse** x (not with `≥` tail for discrete distributions); `T > [Tail]` change; `T > [Input Descriptions]`; `T > [View Window]` (view-only); `T > [Fade I/O]`; `T > [Save Probabilities in List]` (List mode only); graph displayed with shaded tail (p. 57–58). |
| Precision/ranges | ∞ represented as 9.99×10⁹⁹, −∞ as −9.99×10⁹⁹; inverse of discrete distribution returns integer, precision drops if p has ≥10 digits; **Out of Domain** for e.g. Binomial Numtrial ≥100,000 or p within 0<p≤0.00001 or 0.99999≤p<1; Normal abs(μ)≥1×10¹⁰ or ≤1×10⁻¹⁰ or σ≥1×10¹⁰; Poisson λ≥1,000; Geometric p≤0.00001 or ≥0.99999; Hypergeometric n≥201 or M/N≥100,000; χ² df≥1×10¹⁶; F n:df or d:df ≥2,000,001 (p. 58). |

### 4.4 Spreadsheet (pp. 59–76)

**Purpose:** spreadsheet with formulas and cell references; statistics and statistical graphs from cell ranges; CSV import/export; variable store/recall; receives output from Geometry animation tables and Database periodic table.

| Aspect | Details |
|---|---|
| Tab | **Spreadsheet** tab only (file header, column A–Z letters, row 1–999 numbers, cursor, edit box); default file **"SHEET"** auto-created (p. 59). |
| Size/limits | **999 rows × 26 columns**; **max file size ~30 KB** (so not all cells can be filled); **no complex numbers** (p. 59). |
| Selection | Single cell; range with `SHIFT+0` + cursors (edit box shows range; `BACK` cancels); whole row (cursor to column A, press ◀); whole column (row 1, press ▲); entire sheet (◀ from column-A selection or ▲ from row-1 selection) (p. 59–60). |
| Jump | `T > [Edit] > [Jump] > [Go]` (type cell A1–Z999); Move to Top Row / First Column / Bottom Row / Last Column (p. 60). |
| Cell data types | Constants (numbers or expressions without `=`; right-aligned), **Formulas** starting `=` (evaluated; right-aligned), **Text** starting `"` (left-aligned, thick left marker). Alpha letters typed as constant resolve to alpha-variable values (p. 60–61). |
| Fill / Sequence | `T > [Fill]`: formula + cell range (range like B1:B3); `T > [Sequence]`: Expression, Variable, Start/End, Increment, 1st Cell — overwrites existing data in target range (p. 62–63). |
| Copy/Cut/Paste | `T > [Copy & Paste]` / `T > [Cut & Paste]`: status bar "[OK]: Paste" lets you paste repeatedly until `BACK`; cut-and-paste recalculates pasted formulas even if Auto Recalculation Off (p. 63–64). |
| Cell references | Relative (`A1`), absolute (`$A$1`, `$A1`, `A$1`); out-of-range after copy → column/row replaced by `?` and cell shows `ERROR`; `$` via `CATALOG > [Spreadsheet] > [$]`; **Grab** (`T > [Grab]`, status "[OK]: Enter this cell's ref", TOOLS→Jump still works) (p. 64–65). |
| Special commands | `CellIf(cond, expr1, expr2)` (equality or inequality condition), `CellMin(range)`, `CellMax()`, `CellMean()`, `CellMedian()`, `CellSum()`, `CellProd()` via `CATALOG > [Spreadsheet]` (p. 65–66). |
| Editing | `T > [Edit] > [Cell]` to edit in edit box; Sort Ascending/Descending (single row/column range); Delete/Insert Row/Column (multiple selectable; Range ERROR if existing data pushed outside A1:Z999); `T > [Delete] > [All]`; `T > [Clear] > [Content]/[Format]/[All]` (p. 66–67). |
| Files | `T > [File] > [New]` (typing existing name opens it), `[Open]`, `[Save As]`, `[Delete]` (deleting current non-SHEET file opens SHEET; deleting SHEET auto-creates new SHEET) (p. 67). |
| CSV | `T > [CSV] > [Save As]` / `[Load]`; formulas not saved, only results; ERROR cells saved blank; recalculation is **not** automatic before CSV save (`T > [Recalculate]` first) (p. 68, 298–299). |
| Cell appearance | `T > [Color]`: Char Color, Area Color, Paint Style (Normal/Lighter); apply with BACK (p. 68). |
| Variable store/recall | `T > [Memory] > [Store]` / `[Recall]`: Alpha (single cell, save only), List / Vector (single row or column range), List file / Matrix (multi-row/col range); formatting discarded; empty/text/ERROR cells → error for alpha, 0 for others; recall follows Cursor Moves direction; out-of-bounds → error (p. 68–69). |
| Recalculation | `S > [Auto Recalculation]` On◆; manual `T > [Recalculate]` (needed after Angle setting change or when alpha/function variable referenced in a formula changed even if Auto is On) (p. 70). |
| Statistics from cells | Setup tab task chooser (as Statistics); 1-var/2-var with/without frequencies using cell ranges (`1VarXCell`, `1VarFreq`, `2VarXCell`, `2VarYCell`, `2VarFreq`); summary/regression Results; 1-var & 2-var graphs with `XCellRange`/`YCellRange`, Pie uses **Category** + Data ranges, Bar uses Category + Data1–3 (same row count; Data2 gap → Condition ERROR); same Graph-tab ops as Statistics (p. 70–76). |
| Settings | `Auto Recalculation` On◆/Off; `Edit Box Shows` Formula◆/Value; `Cursor Moves` Down◆/Right (p. 76, 266). |
| Known gaps | No financial/date functions; no conditional formatting (vs fx-CG50) (hpmuseum forum); cell edit only through TOOLS (Calculator Culture/hpmuseum) — reviewers call this the main UX flaw. |

### 4.5 Graph&Table (pp. 77–91)

**Purpose:** the flagship 2D graphing app: function/inequality editor, graph window with analysis, and numeric table.

| Aspect | Details |
|---|---|
| Tabs (cyclical) | **Function** → **Graph** → **Table** → Function (`▶`/`◀`; `BACK` returns toward Function) (p. 77, 82). Tabs hideable on Graph via PAGE DOWN (p. 82). |
| Function capacity | Up to **20** functions of mixed types (p. 77). |
| Function types | `y=` (Cartesian), `r=` (polar), `Param` (Xt, Yt), `X=` (Cartesian X=f(Y)), inequalities `y>`, `y<`, `y≥`, `y≤`, `X>`, `X<`, `X≥`, `X≤` (chosen from Setup menu `[Type]`; applies only to next input) (p. 78). |
| Special inputs | Composite functions `y1(y2)` up to **5 nesting levels**; parameter sweep `Ax²−1,[A=1,2,3]` (multiple graphs at once; colour/line style fixed); list input `{1,2,3}x²` (equal lengths; else Dimension ERROR); domain restriction `x²,[0,2]`; single value `(A=1)` syntax; only one variable assignable per function (p. 79). |
| Built-in templates | `T > [Built-In Function]`: `y=Ax+B`, `y=A(x−B)²+C`, `y=Ax²+Bx+C`, `y=Ax³+Bx²+Cx+D`, `y=Asin(Bx+C)`, `y=Acos(Bx+C)`, `y=Atan(Bx+C)` (p. 87–88). |
| Linear templates (2.10) | `T > [Linear Equation (templates)]`: `ax + by + c = 0` and `y − y1 = m(x − x1)`; coefficient prompts; `b=0` in the first form is treated as an `[X=]`-type function (p. 79–80). |
| Inequalities | Fill region: `S > [Ineq Region Type]` **Union◆** (fill each condition's area) or **Intersection** (fill only area common to all); change symbol via `T > [Change Symbol]` (p. 80–81). |
| Editing | `◀`/`▶`/`EXE` to edit; overwrite by typing; `T > [Change Symbol]`; delete one line with `DEL` or `T > [Delete] > [Delete Formula]` (Parametric: highlight either Xt or Yt); `AC` or `T > [Delete] > [Delete All]` (p. 81). |
| Style & selection | `T > [Line Style]`, `T > [Line Color]` (icons shown left of line); `T` menu on a line toggles `[Select]` On/Off (drawn & tabulated) (p. 81). |
| Tabulation eligibility | Only `y=`, `r=`, `Param` functions generate tables; `X=` or `ax+by+c` with b=0 → "Invalid Graph Type" error (p. 81). |
| Draw & View Window | `▶` (or ✔ OK) to Graph shows **View Window dialog** first unless `S > [Show V-Win Settings]` Off; fields: xMin, xMax, xScale, yMin, yMax, yScale, x Dot Value (derived; editing it updates xMax); T/θ min, max, pitch; `Pre-set Windows`: Initialize, Trigonometric, Standard, Square (Y Base / X Base) (p. 82–83). |
| Graph window ops | Cursor pan; `+`/`−` zoom; `T > [View Window]`; `T > [Zoom]` (Zoom Auto, Zoom Box, Zoom In, Zoom Out, Zoom Square, Zoom Integer, Zoom Round, Zoom Original, Zoom Previous, Zoom In/Out Factors dialog); `T > [Pan]` (grab point with OK, hand drag, OK drop, BACK exit); `T > [Fade I/O]` (16-bit background image opacity); `T > [Graph Solve]`; `T > [Trace]`; `T > [Modify]`; `T > [Sketch]`; paste `SHIFT+.` to graph a copied expression (p. 82–89). |
| Graph Solve | Root, Maximum Value, Minimum Value, Intersection (y=f(x) and y-inequalities), ∫dx (plain ∫dx; `[Root]` integral+area between roots; `[Intersection]` between intersections; `[Mixed]` between intersection & root or typed x), y-Intercept, x-Cal (given y; not for parametric), y-Cal; multiple graphs flash-select via ▲▼ then OK; ◀▶ cycles among multiple roots/intersections; accuracy may degrade at tangencies/inflection points; >21 roots/intersections in range → error (p. 85–86). |
| Trace | Crosshair pointer; ◀▶ move along graph; type x value + OK to jump; ▲▼ switch graphs; OK plots a coordinate dot (red solid if on graph curve, red circle otherwise); `S > [Derivative]` On adds derivative coefficient; `S > [Coord]` hides coords; `S > [Show Equation]` shows equation (p. 87, 269, 271). |
| Modify | Up to 5 alpha-variable coefficients (e.g. `y=Ax²+Bx+C`); `T > [Modify]`; ▲▼ select coefficient, ◀▶ step value (or type value); displays values + step bottom-left; `T > [Copy]` copies modified function to another slot; **2.10 adds `+`/`−` zoom and more tools options** (p. 87–88; [OS-UK]). |
| Sketch | Clear Screen, Tangent Line (OK plots tangency dot; ◀▶ move), Normal Line, Inverse (exits after draw), Plot (toggle), Line, Circle, Vertical Line, Horizontal Line, Pen (cursor keys), Text (ASCII? limited by key input; DEL ignored); drawn per `Plot/Line Color` and `Sketch Line` settings (p. 88–89). |
| Table tab | Domain via `T > [Set Table Domain] > [Range]` (Start/End/Step) or `[List]` (List 1–26); `T > [Graph Points]` / `[Graph Points (Joined)]` draw plot on Table tab using View Window; edit/overwrite x; `T > [Row] > [Add]/[Insert]`, `T > [Delete] > [Row]/[Table]`, `T > [Edit]`, `T > [Store List]` (column → list number) (p. 89–91). |
| Table with Graph | `S > [Table with Graph]` On → split view (table right, graph left); `T > [Switch Active Window]`; `T > [Graph-Link]` puts crosshair on graph at table cursor row and follows cursor (requires a graph already drawn) (p. 91). Derivative column y′ when `S > [Derivative]` On (p. 82). |
| Settings | Graph group: Table with Graph (Off◆/On), Show V-Win Settings (On◆/Off), Grid (Off◆/Line◆/On), Axes (Off*◆/On/Scale◆), Label (On◆/Off), Coord (On◆/Off), Show Equation (On◆/Off), Graph Simultaneously (On/Off◆), Plot/Line Color (…Green◆…), Sketch Line (Normal◆/Thick/Broken/Dot/Thin), Draw Type (Connect◆/Plot), Background (Graph) None◆/Open, Ineq Region Type Union◆/Intersection, Derivative Off◆/On, plus General (Angle, Complex Mode…, Display, Fraction Result, √π Result, ×10ˣ Key, Show Option Numbers, FORMAT Key) (p. 267–272). *Geometry defaults Grid/Axes Off. |
| Out-of-range dialog | `[View Window]`, `[Auto Zoom]`, `[Cancel]` (p. 77). |

### 4.6 Dyna Graph (pp. 92–95)

| Aspect | Details |
|---|---|
| Purpose | Animate a coefficient (alpha variable) varying over a range, re-drawing the graph continuously to show its effect (p. 92). |
| Tabs | **Function** (shared with Graph&Table Function tab — same 20 slots, both directions) → **Setup** → **Graph** (p. 77, 92–93). |
| Function types | `y=`, `r=`, `Param` only; built-in templates `y=Ax+B`, `y=A(x−B)²+C`, `y=Ax²+Bx+C`, `y=Ax³+Bx²+Cx+D`, `y=Asin(Bx+C)`, `y=Acos(Bx+C)`, `y=Atan(Bx+C)`; line colour only (no line style) (p. 93–94). |
| Setup tab | `[Variable]` choose coefficient to vary; assign values to other coefficients (e.g. `A`/`C`); `T > [Range]` Start/End/Step (defaults 1→5 step 1); `T > [Speed]` Stop&Go, Slow, Normal, Fast; `T > [View Window]` (p. 92–95). |
| Run | `▶` draws & animates; after 10 increase/decrease iterations returns to Setup (unless Looping On); `AC` interrupts; Stop&Go requires ◀▶ (p. 93, 95). |
| Limits | Only one function graph at a time; multiple selected → "Too Many Functions" on Setup tab (p. 94). |
| Settings | `Looping` On/Off◆; `Locus` On/Off◆ (show loci of all drawn graphs); `Processing Speed` High (every other x dot, faster; y= only) / Normal◆ (p. 95, 267). |

### 4.7 Conic Graphs (pp. 96–99)

| Aspect | Details |
|---|---|
| Purpose | Graph conics from built-in Cartesian, polar, or parametric equation templates and analyse them (p. 96). |
| Flow / tabs | **Type** menu (Cartesian / Polar / Parametric) → **Equation** tab (template list) → **Setup** tab (coefficients, line colour, View Window) → **Graph** tab; `BACK` x3 returns to Type menu (p. 96–97). |
| Templates | Example Cartesian `X=AY²+BY+C`, `Y=A(X−H)²+K`, hyperbola form `(Y−K)²/A² − (X−H)²/B² = 1`, etc.; Polar `R=2Acos(θ)`; Parametric set (full template list is shown in screenshots, not enumerated in extracted text ⚠) (p. 96–99). |
| Graph Solve | Per conic type: Focus (parabola/ellipse/hyperbola), Directrix (parabola), Vertex (parabola/ellipse/hyperbola), Axis of Symmetry (parabola), Latus Rectum (parabola), Center (circle/ellipse/hyperbola), Radius (circle), Asymptotes (hyperbola), Eccentricity (parabola/ellipse/hyperbola), x-Intercept, y-Intercept (all); ◀▶ to move among 2 foci, 4 vertices etc. (p. 97–98). |
| Tools | Graph tab: View Window, Graph Solve, Trace (with derivative when Derivative On), Modify (coefficients A,H,K etc. with step/◀▶/typing, exit BACK — plus 2.10 Zoom improvements), Zoom, Sketch (no Tangent Line/Normal Line/Inverse), Pan, Fade I/O (p. 97, 99). |
| Stored data | CONICS main-memory group (p. 246). |

### 4.8 3D Graph (pp. 100–110)

| Aspect | Details |
|---|---|
| Capacity | **3 slots** total mixing templates and manual functions on Function tab (p. 101). |
| Tabs | **Function** → **Graph** (cyclical; `BACK`/`◀` returns) (p. 100–101, 105). |
| Templates (`T > [Enter Equation] > [Templates]`) | **Line**: symmetric `(X−X0)/a=(Y−Y0)/b=(Z−Z0)/c`; vector `r = r0 + t·v`; line through 2 points; point + direction vector. **Plane**: `aX+bY+cZ+d=0`; vector `r = r0 + s·u + t·v`; plane through 3 points. **Sphere**: `(X−a)²+(Y−b)²+(Z−c)²=r²`; general `X²+Y²+Z²+aX+bY+cZ+d=0`. **Cylinder**, **Cone** (p. 102). |
| Template validation | Zero direction components, identical points, collinear 3 points, r≤0, sphere condition `a²+b²+c²>4d`, cylinder radius ≤0 or Zmin=Zmax, degenerate cone → error dialog (p. 103). |
| Manual functions | `Z=` (Cartesian z=f(x,y)); `Parametric` (Xst, Yst, Zst as functions of S,T); `x-Axis Rotate` and `y-Axis Rotate` (solid of revolution from Y=f(X), 360° about X or Y) (p. 103–104). CATALOG within Z=/Param limited to Absolute Value and Hyperbolic Calc categories (p. 104). |
| Styling / selection | Line Color, Area Color (icons at left); `T` `[Select]` On/Off per line (p. 104–105). |
| View Window | x/y/z Min, Max; x/y Grid (2–50, divisions / calculation points); S/T Min, Max, Grid; viewpoint **Angle θ** (−180°,<θ<180°, clockwise rotation of x-axis) and **Angle φ** (0°<φ<360°, z-axis tilt) always in **degrees**; `[Pre-set Windows] > [Initialize]`; min/max abs(value) < 1×10⁹⁸; larger grids = finer but slower (p. 105–106). |
| Graph navigation | Cursor keys rotate 3D graph manually; `+`/`−` zoom; `T > [Zoom]` (Zoom In/Out, View From pos x/y/z Direction, Zoom Original); `T > [Rotate]` auto-rotate (stops after 2 full rotations; `AC` to stop early); tabs cannot be hidden? (tabs stay) (p. 105, 109). |
| Cross sections | `T > [Graph Solve] > [Draw Cross Section] > [Cross X]/[Cross Y]/[Cross Z]` for template-drawn lines/planes/spheres/cylinders/cones; outline highlighted in opposite colour, drawn in forefront plane; `T > [View From pos x/y/z Direction]`, `T > [Zoom Original]`; `PAGE UP/DOWN` or direct coordinate input moves the cutting plane (p. 106–107). |
| Intersection (fx-CG100 only) | `T > [Graph Solve] > [Intersection]` for template lines/planes: line–line, line–plane, plane–plane; coordinates or parametric equation of intersection shown lower-left; messages **NOT FOUND** (no intersection) / **COINCIDENT**; with 3 objects, PAGE UP/DOWN cycles combinations (p. 107–108). |
| Relationship (fx-CG100 only) | `T > [Graph Solve] > [Relationship]`: line–line (INTERSECT, ORTHOGONAL, PARALLEL, SKEW LINES, COINCIDENT), line–plane (INTERSECT, ORTHOGONAL, PARALLEL, ON THE PLANE), plane–plane (INTERSECT, ORTHOGONAL, PARALLEL, COINCIDENT) (p. 108–109). |
| Trace | Crosshair; cursor keys move; typing x,y (Z= and parametric) jumps; PAGE UP/DOWN switch between multiple graphs (p. 109). |
| Sketch | Clear Screen, Plot (toggle), Text (p. 110). |
| Settings | `3D Axes` On◆/Off, `Box` On◆/Off, `3D Label` On◆/Off; general items (p. 110, 268). |
| Data | 3DGRAPH group (p. 247). |

### 4.9 Recursion (pp. 111–118)

| Aspect | Details |
|---|---|
| Tabs | **Sequence** → **Table** (table or graph) (p. 111, 115). |
| Formula types | `un` (general term; up to three sequences un, vn, wn), `un+1` (two-term), `un+2` (three-term), `un,vn`, `un,vn+1`, `un+1,vn`, `un+1,vn+1` (p. 112). |
| First term | `u0` or `u1` (and `v0`/`v1`); for un+2 both first and second terms input (p. 112–113). |
| Domain | Set Table Domain: Start (0 or positive integer), End (positive integer > start; End ≤ Start+998 and ≤1×10⁶) (p. 112). |
| Input limits | Circular mutual references (e.g. vn inside un and un inside vn with un,vn type) → Circular ERROR at table creation; w references unsupported for pair types → Syntax ERROR; both inputs still allowed on Sequence tab (p. 113). |
| Table columns | n; un/vn/wn; with `ΣDisplay` On adds cumulative sums Σun/Σvn/Σwn (from first term or start) (p. 114). |
| Table tools | Set Table Domain, Graph Points, Graph Points (Joined), Web Graph (un+1 only), Phase Graph (un/un+1/un+2 types), View Window, Store List, Delete (returns to Sequence tab), Switch Active Window / Graph-Link in split view (p. 115–118). |
| Phase Graph | x = sequence higher in list, y = lower; colour of higher sequence; if 3 sequences selected choose pair; if ΣDisplay On choose sequence or cumulative sum (p. 115–116). |
| Web Graph | For `un+1`: set `Set Web Graph Start > [unStart]` = u0; graphs y=f(x) and y=x; each `OK` draws one cobweb step (example: 20 presses shows convergence); `BACK` exits (p. 116–117). |
| Graph ops | View Window, Trace, Zoom, Sketch, Pan, Fade I/O, Table with Graph split, page hide tabs (p. 118). |
| Settings | `ΣDisplay` On/Off◆, `Table with Graph` Off◆, plus Graph/general settings (p. 267, 271). |

### 4.10 Equation (pp. 119–121)

| Aspect | Details |
|---|---|
| Tabs / type flow | **Type** tab → (`Simultaneous` → **Unknowns** tab → **Editor** tab → **Result** tab) or (`Polynomial` → **Degree** tab → **Editor** → **Result**) or (`Solver` → **Setup** tab → **Result**) (p. 119–121). |
| Simultaneous | Linear systems **2 to 6 unknowns**; coefficient grid editor; results on Result tab; "Infinitely Many Solutions" message; solver uses inverse matrix M⁻¹ so accuracy degrades as det(M)→0; display exact √/π form when `√π Result` On and possible (p. 119). |
| Polynomial | Degree **2 to 6** (`a2X²+a1X+a0=0` …); coefficients on Editor; Result tab lists roots, multiplicity count next to repeated roots; complex roots per Complex Mode; **discriminant Δ shown for quadratics (2.10+)**; discriminant may display ERROR for extreme coefficients; `SETTINGS` ignored on Result tab (operate on Editor tab); multiple roots may be inaccurate or error (p. 119–120). |
| Solver | Numerical single-root solver: Setup tab `Eq` line accepts `=` equation (no `=` → expression=0), `T > [Recall]` brings Graph&Table function; `OK` lists equation variables → choose Solve-for; then enter known values (cursor advances), optional initial estimate and `Lower=`/`Upper=` bounds; Result tab shows solution, `Lft=`/`Rgt=` residual comparison, convergence warning icon when convergence is judged insufficient; uses **Newton's method**; returns only **one** solution; x and X treated as same (p. 120–121). |
| Data | EQUATION main-memory group (p. 246). |

### 4.11 Num Ineq — fx-CG100 only (p. 122)

| Aspect | Details |
|---|---|
| Purpose | Solve 2nd-, 3rd-, or 4th-degree polynomial inequalities numerically/symbolically-exact display. |
| Flow / tabs | **Degree** tab (a2X²+a1X+a0 … quartic) → **Type** tab (choose inequality direction: `>`, `<`, `≥`, `≤` on that degree's template) → **Editor** tab (coefficients) → **Result** tab (p. 122). |
| Outputs | Solution interval(s) with correct inequality relations; `√π`/exact form when `√π Result` On and possible; **"No Solution"** (e.g. x²<0) and **"All Real Values of X"** (e.g. x²≥0) messages; cell detail shown bottom-right as cursor moves; `SETTINGS` ignored on Result tab (p. 122). |
| Availability | fx-CG100 only (absent on fx-1AU GRAPH); main-memory group NUMINEQ; disabled in IB and Texas exam modes (p. 122, 246; [TP-2.10]). |

### 4.12 Python (pp. 123–144)

**Purpose:** write, save, edit and run MicroPython scripts and use an interactive Shell; draw graphics with Casio-provided modules.

| Aspect | Details |
|---|---|
| Engine | Adapted **MicroPython 1.9.4**; explicitly not all MicroPython functions/modules/libraries; numeric results may differ from other apps (p. 123). |
| Tabs | **Editor ↔ Shell** (cyclical); `▶`/`◀` or `T > [Run]` runs the script in Shell (`BACK` returns to Editor) (p. 123, 125, 127). |
| Startup file | Entering the app always opens **module.py** (auto-created in Storage; recreated if deleted) (p. 123–124, 263). |
| File ops | `T > [File] > [New]/[Open]/[Save As]/[Save]/[Delete]`; `[Delete]` cannot delete currently open file; `AC` or `T > [Delete All]` clears Editor buffer; `T > [Jump]` go to line number; `T > [Shell]` opens Shell without running (p. 124–127). |
| Limits | **300 lines × 255 characters per file**; Shell input ≤255 chars, output ≤509 chars/line, Shell history **200** lines (cleared on Delete All or leaving app); running unsaved script prompts `[Yes]` save&run / `[No]` run unsaved / `[Cancel]` (p. 124–125, 127). |
| Editor input | Auto **lowercase alpha-lock** on entry (status bar shows lowercase marker); `ALPHA` → uppercase alpha-lock; `ALPHA` again → off (p. 124). Key remapping table: `x²`→`**2`, `^`→`**`, `×10ˣ`→`*10**`, `sin/cos/tan`→`sin()/cos()/tan()`, `SHIFT+…`→`asin()/acos()/atan()`, `ln`→`log()`, `log`→`log10()`, `√`→`sqrt()`, `eˣ`→`exp()`, π→`pi`, `i`→`1j`, `:` via `SHIFT+comma`, `=` via `SHIFT+(=)` (p. 125). |
| Character Select | `T > [Character Select]` shows a character palette at bottom of screen for alpha/symbols/operators (p. 125). |
| Autocomplete | Typing alpha characters pops candidate commands (only the `CATALOG` menu items); ▲▼ scroll, `▶`/OK accept, `◀` dismisses (also moves cursor back 1); **cannot be disabled** (p. 125–126). |
| Auto-indent & blocks | `EXE` newline; after trailing `:` auto-adds 2 spaces; continues existing indentation; selecting block commands from Catalog (`if:else`, `for:range()`) inserts multi-line template (in Shell only first line) (p. 126). |
| Catalog (Python) | App-specific `CATALOG`: `[Built-in]`, `[math]`, `[random]`, `[matplotlib.pyplot]`, `[turtle]`, `[casioplot]`, `[Symbol]`, `[All] > [a]…[z]` (jump by typing letters) (p. 126). |
| Variable menu | `V` in Editor → globals/user functions defined in the displayed .py file; `V` in Shell → globals/functions defined by the last executed file before Shell initialization; excludes locals, nested functions, arguments, classes, imported names, Shell-defined variables (p. 126–127). |
| Shell & init | `>>>` prompt; `* SHELL Initialized *` marker; moving Shell→Editor clears Shell heap; Shell variables/functions come from most recently executed script; `AC` or `T > [Delete All]` clears Shell history (p. 127). |
| `matplotlib.pyplot` (proprietary subset) | `show()` (renders drawing screen; clears pending graphs/axis/grid settings; multiple show() calls only keep content between second-to-last and last call; `BACK` returns to Shell), `axis(listxy)` / `axis("on"/"off"/"auto")` / `axis()` (default [0,1,0,1]; auto only valid after a draw call), `grid(option[,color])`, `plot(x,y[,color])` or `plot([listx,]listy[,color])` (points drawn as `+`), `bar(x,y[,width])`/`bar(listx,listy[,width])` (default width 0.8), `scatter(x,y)`/`scatter(listx,listy)`, `hist(x[,bins])`/`hist(listx,listbins)` (bins default 10; bin edges sorted; interior boundaries go to upper class except max), `arrow(x,y,dx,dy[,edgecolor[,facecolor[,head_width[,head_length]]]])` (default black edge, blue head, head_width 0.003, head_length 1.5×head_width), `text(x,y,text)` (always black). Colour keywords: b/blue, r/red, g/green, m/magenta, k/black, c/cyan, y/yellow, w/white, grey, orange, purple, brown, pink. Auto colour sequence across successive calls: blue, red, green, magenta, black, cyan, yellow (reset by show()) (p. 127–133). Unknown PC kwargs (e.g. shape keywords) ignored (p. 130). |
| `turtle` (proprietary subset) | Fixed canvas coordinates origin (0,0), x −192…191, y −95…96. Pen: `pendown, penup, pencolor(colorstring or list RGB 0–1), pensize/width(0–5)`. Movement: `right(a), left(a), setheading(a), forward(n), backward(n), goto(x,y), setposition(x,y), setx, sety, home`. Drawing: `circle(radius[,extent=360])`, `write(text)`. State: `shape("classic" or "turtle")`: default classic; `speed(0–10 or "fastest/fast/normal/slow/slowest")` default 5; `showturtle/hideturtle`; getters: `isvisible, isdown, xcor, ycor, position, distance(x,y), towards(x,y), heading`. `reset()` (clear + initial turtle), `clear()` (clear canvas keep turtle). Defaults: (0,0), heading 0° east, black, pen down, width 1, speed 5, visible, classic (p. 134–140). |
| `casioplot` | Pixel framebuffer 384×192: `show_screen()`; `clear_screen()`; `set_pixel(x,y[,color])` (0≤x≤383, 0≤y≤191, out-of-range silently ignored); `get_pixel(x,y)` → 256-level RGB; **`getkey()`** returns the key code of the calculator key pressed at the time of execution (key-code matrix printed on p. 142); `draw_string(x,y,s[,color[,size]])` ASCII only, size `"large"/"medium"/"small"` (default medium); colour = 256-shade RGB tuple/list default (0,0,0); drawing screen updated on each `show_screen()` and when script finishes, cleared on `clear_screen()` or Shell init; `BACK` returns to Shell; `AC` stops script (p. 141–143). |
| File compatibility | `.py` stored in Storage Memory; ASCII only; CR+LF newlines; 2-space auto indent; external files: ASCII filenames (none of: backslash, slash, colon, asterisk, question mark, quote, angle brackets, pipe, dot), 8-char display truncation (`AAAABB~1.py`); files >300 lines or >255 chars/line cannot open in Editor → import via `from <filename> import *`; tabs replaced by 2 spaces; any newline style converted to CR+LF on open; opening/saving alters external files (p. 143–144). |
| Interfaces with calculator data | No documented access to calculator list/matrix/alpha variables from Python; Variable menu shows only Python globals; reviewers note Python "can't access calculator variables/data" (hpmuseum forum); manual's only cross-link is file transfer as USB drive (p. 143, 262–265). |
| Exam Mode behaviour | File names ≤5 chars, lowercase alphanumeric only; `.py` stored in Main Memory instead of Storage; low main memory → "Memory ERROR" (p. 255). Python is blocked in IB, Texas (and presumably Netherlands) modes, allowed in Portugal/UK per [TP-2.10]. |
| Settings | None app-specific documented (general settings apply). |

### 4.13 Base-N (pp. 145–147)

| Aspect | Details |
|---|---|
| Purpose | Integer arithmetic in binary/octal/decimal/hexadecimal with **results always shown in all four bases** (Hex, Dec, Oct, Bin), logical/bitwise ops on 32-bit values. |
| Base switching | `FORMAT` cycles input base **Decimal → Hexadecimal → Binary → Octal**; current base shown on line 2 (p. 145). |
| Input | Hex digits A–F via keys/menu (`XA`, `eB`, `jC`, `gD`, `iE`, `NF`) or `C > [Hex Value]`; per-number base prefix `d`, `h`, `b`, `o` via `C > [Base Prefix]` (e.g., `d10` = 10₁₀, `b111` = 111₂); **no decimal fractions or exponents** (truncated if produced) (p. 145). |
| Ans | Separate from Calculate's Ans; `ALPHA+F` inserts; `FORMAT` clears calculation & results but keeps Ans; Ans reset to 0 on exiting the app (p. 146). |
| Logic / negative | `C > [Logic Operation]`: `Neg(` (two's complement), `Not(` (one's complement), infix `and`, `or`, `xor`, `xnor` (bitwise); negative binary/octal/hex shown as 32-bit two's complement (p. 146). |
| Ranges (32-bit) | Binary 0…0111…1 / 1000…0…1111…1; Octal 0…17777777777 / 20000000000…37777777777; Decimal −2,147,483,648…2,147,483,647; Hex 00000000…7FFFFFFF / 80000000…FFFFFFFF (p. 147). |
| Catalog | App-specific catalog (Base Prefix, Hex Value, Logic Operation) (p. 12, 145–146). |

### 4.14 Financial (pp. 148–158; v2.20 redesign)

| Aspect | Details |
|---|---|
| Purpose | Standard financial maths modes with variable solving, per-mode graphs, tables and reference formulas; Casio warns results are reference values only (p. 148). |
| Tabs (v2.20) | **Financial** (mode list) → **Setup** (mode title line + unknown selector line + inputs and computed results merged) → **Graph**; Depreciation adds a **Table** tab (year-by-year). TI-Planet notes v2.20 removed the separate Result tab (was 4 tabs, now 3) ([TP-2.20]). |
| Modes (9) | **Simple Interest** (SI, FV(SI)); **Compound Interest** (n, I%, PV, PMT, FV, P/Y, C/Y); **Cash Flow** (NPV, IRR, NFV, PBP; CF0…CFn up to n=254); **Amortization** (PM1, PM2, n, I%, PV, PMT, FV, P/Y, C/Y; outputs INT, PRN, BAL, ΣPRN, ΣINT); **Conversion** (EFF ↔ APR, n); **Cost/Sell/Margin**; **Days Calculation** (days between dates; days after/before); **Depreciation** (SL, FP, SYD, DB, I% depreciation rate); **Bond Calculation** (PRC, YLD, INT, CST; d1, d2, RDV, CPN, YLD) (p. 149–158). |
| Solve-for mechanism | Highlight the unknown row (cursor button row) and ◀▶ cycle items, or `T > [Solve for]`; result lines display-only for some outputs (SI, FV(SI); FP line and below in Depreciation; INT/CST in Bond); execute by moving to the ✔ button row and OK; missing/misconfigured parameters → error (p. 148–152). |
| v2.20 interaction | Mode title row active: ◀/▶ switch problem type; second row selects unknown with ◀/▶; TOOLS offers old popup menus for unknown and problem type; variables that can only be unknowns cannot be typed; new solve-for targets: Depreciation Rate (I%), Bond Accrued Interest (INT) and Dirty Price (CST) ([TP-2.20]; p. 151–152). |
| Graph | `T > [Graph Color]`; `▶` draws graph; Trace cycles values (e.g., Simple Interest: PV → SI → FV with ▶, reverse with ◀); `BACK` returns to Setup (p. 148–149). |
| Bond extras | `T > [Display Memorandum]` on Bond Setup shows PRD, N, A, B, D day-count values; `T > [Show Coupon Payment Day]` (only when Days/Year=365) scrolls coupon payment dates (p. 153). |
| Settings | `Payment Point` Beginning/End◆ (Compound Interest, Amortization); `Number of Days/Year` 365◆/360 (Simple Interest, Days Calculation, Bond); `Interest Paid` Annually◆/Semi-annually (Bond) (p. 158, 266–267). |
| Formulas & caveats | Full I/O terms and formulas documented p. 153–158; PV/FV sign convention (one positive one negative); I%, IRR, YLD solved by Newton's method (approximate; check with institution); Cash Flow uses DCF (p. 154–158). |
| Data | FINANCE main-memory group (p. 246). |

### 4.15 Geometry (pp. 159–187)

**Purpose:** dynamic geometry construction, measurement, transformations, animation and locus tracing. **Its Angle, Grid, and Axes settings are isolated to the Geometry app**; Angle defaults to Degree in this app; new files reset settings & View Window (p. 159, 168).

| Aspect | Details |
|---|---|
| Drawing (TOOLS > [Draw]) | Point (also snaps onto existing line/side/circle and labels it), Line Segment, Line, Ray, Vector, Circle (centre+point), Arc (centre, start, end; CCW), Semicircle by Diameter; persistent tools repeat until `BACK`/`AC` (p. 160–161). |
| Draw Special | Triangle, Isosceles Triangle, Rectangle, Square (2 points); Polygon (≥3 points, click first vertex to close, `BACK` finalises open polyline); Regular n-gon (3–12); **Function f(x)** graph y=f(x) drawn in **Radian always**; object maximised to fit if second point coincides (p. 161–162). |
| Pointer helpers | Cursor keys (held = fast); number keys 1–9 jump pointer to 3×3 screen anchor positions (7 8 9 / 4 5 6 / 1 2 3) (p. 159–160). |
| Text | `T > [Option] > [Text]` up to **31 chars** (auto alpha-lock); edit via `V` measurement box → OK (p. 162–163). |
| Undo/Redo | `/` key or `T > [Edit] > [Undo/Redo]`; not available for Clear All, selection changes, View ops, or setting changes (p. 163). |
| Selection | Hover + OK selects object (thick outline, diamonds); `ALPHA` or `T > [Edit] > [Select Figure]` selects whole polygon/semicircle; circle by circumference; OK on selected object/vertex/side deselects portion; Select All / Deselect All (`AC`) (p. 164–165). |
| Move / Delete | Select + `X` enters move (rectangle preview, cursor keys, OK commits; `AC`/BACK cancels move); `DEL` or `T > [Edit] > [Delete]` deletes; `Clear All` (confirmation; or `AC` twice with nothing selected) (p. 165–166). |
| Hide / order / style | `T > [Option] > [Hide]/[Show All]`; `T > [Properties] > [to the front]/[to the back]/[All Text]`; `T > [Color Select] > [Char Color]`, `[Line Style]`, `[Line Color]`, `[Area Color]`, `[Paint Style]` Normal/Lighter; three selected points can define a filled triangle region (p. 166–167). |
| Files | `T > [File] > [New]`, `[Open] > [Main Memory]/[Storage Memory]` (opens `.g4p`/`.g3p` image or `.g4p` geometry file with background), `[Save As]`, `[Delete] > [Main Memory]/[Storage Memory]`. New file resets View Window + Angle(Degree), Angle Unit(On), Length Unit(Off), Grid(Off), Grid Space(1), Axes(Off). Background image opacity via `T > [Properties] > [Fade I/O]` (16-bit only); saving a file with background keeps `.g4p` with embedded geometry data (p. 167–168). |
| View | `T > [View] > [View Window]` (X Minimum, X Maximum, Y Middle; y length auto 1:2; presets Initialize); `[Pan]`, `[Scroll]` (`.` key), `[Zoom Box]`, `[Zoom In]` (`+`), `[Zoom Out]` (`-`), `[Zoom to Fit]` (`FORMAT`; not for Function graphs) (p. 168–170). |
| Construct | Perpendicular Bisector, Perpendicular Line, Midpoint, Intersection Point (incl. extended line segments), Angle Bisector, Parallel Line (with `>` mark), Tangent (to circle/semicircle/arc/function graph); `Attached Angle` between two segments/sides (p. 170–171). |
| Transformations | Reflection (select axis: segment/line/ray/side/x-axis/y-axis); Translation (Select Vector / Enter Vector x,y); Rotation (centre + CCW angle); Dilation (centre + scale 0.1≤abs(x)≤10; negative scale inverts); Point Reflection (180°) (p. 172–173). |
| Measurement box (`V`) | Icon palette: Coordinates, Distance/Length, Slope, Angle, Supplementary Angle, Radius, Circumference, Perimeter, Area, Equation (rectangular), Vector components, Tangency, Congruence, Incidence, Rotation angle, Scale of dilation, Label/Text, Expression; icons marked lockable; area of self-intersecting figures flagged with `**` (p. 174–175). |
| Constrain & lock | Typing a value for a measure constrains & locks it; lock/unlock any lockable measure via icon lock toggle or `[Lock]/[Unlock]` menu; `T > [Option] > [Clear Constraint]` unlocks everything (including implicit isosceles congruence); first constrained size may rescale View Window & all objects once (p. 176–178). |
| Pasting & calculations | Paste measurement to canvas (`T` menu [Paste] or `SHIFT+.`; prefix symbols like ∠:, Area:, Eq:); edit labels (≤14 chars); `T > [Option] > [Expression]` → `EXPR=` with `@1`, `@2`… references (`@1X`, `@1Y` for coords/vectors); `T > [Option] > [Area Calc]` picks a filled figure to insert its area; `T > [Option] > [Number Format]` per measurement (Fix0… etc.; default Fix2) (p. 178–181). |
| Animations | Point/curve pairs (curve = segment, circle, semicircle, arc, function); `T > [Animate] > [Add Animation]`, `[Replace Animation]`, `[Go(once)]`, `[Go(repeat)]`, `[Trace]` (selected points become trace points, replaces previous trace points), `[Edit Animations]`, `[Add Table]`, `[Display Table]`, `[Delete]`; stop with `BACK`/`AC`; auto power-off stops animation (p. 182–185). |
| Animation settings | Times (repeat count 0–20, default 10, 0 = until stopped), Steps (2–100, default 20), t0/t1 parameter range −10…10 (default 0→1; can reverse or extend outside object), traces list (p. 185). |
| Animation table | Columns up to **26** (coords x,y, distance/length, slope, radius, circumference, perimeter, area, angle, supplementary angle, vector components, expression); cleared on animation change/add, new trace point, deleting used element, or leaving app; `T > [Store] > [List]` (single column) or `[Spreadsheet]` (whole table → spreadsheet file ≤8-char name, auto-opened next Spreadsheet start) (p. 185–187). |
| Key Help | `0` key or `T > [Key Help]` shows Geometry-app key map for drawing screen (p. 187). |
| Settings | `Angle Unit` On◆/Off; `Length Unit` mm, cm, m, km, in, ft, yd, mile or Off◆; `Grid Space` 0.01–1◆–1000 step 0.01; plus isolated Angle, Grid, Axes (p. 187, 269). |
| Data | GEOM group: `@IMAGE` + named geometry files (p. 247). |

### 4.16 Database (pp. 188–194)

| Aspect | Details |
|---|---|
| Purpose | Periodic table of elements (IUPAC 2021 atomic weights; CRC Handbook 91st ed. electron configurations) and fundamental physical constants (CODATA 2022); values editable and exportable (p. 188, 191). |
| Periodic Table view | Cursor starts at H (Z=1); symbol/atomic number/weight preview; OK opens detail screen: atomic number, symbol, name, properties; electron configuration; **element image + explanatory context blurb** (localised); atomic weight (brackets `[ ]` for elements without stable isotopes = mass number of longest-lived isotope; asterisk `*` next to name; Th, Pa, U exempt) (p. 188–189). |
| Table navigation | Cursor keys; `+` or `TAB ▶` zooms in around cursor, `-`/`TAB ◀`/`BACK` returns to full table (TOOLS disabled while zoomed); `T > [Series]` highlights classification: Transition, Alkali Metals, Alkaline Earth Metal, Halogens, Noble Gases, Rare Earth; `T > [Clear]` unhighlights (p. 189–190). |
| Search | `T > [Search] > [Name]`, `[Symbol]` (alpha lists with letter jump), `[Atomic No.]` (number dialog), `[Weight]` (≤12 digits incl. decimal; finds element with smallest weight ≥ input) (p. 190). |
| Edit/export | `T > [Edit]` or ▶ or number key edits atomic weight (≤12 digits); `T > [1 ↔ [1]]` toggles bracket display; `T > [Initialize]` restores one element, `T > [Initialize Weight]` all; `T > [Store]` (detail screen) stores atomic weight to alpha variable A–Z; `T > [Store]` (table) saves entire table as **Spreadsheet file** (≤8-char name): columns A–D = atomic number (numeric), symbol (text), electron configuration (text), atomic weight (numeric) (p. 189–191). |
| Physical constants | Category list: **Universal, Electromagnetic, Atomic & Nuclear, Physico-Chemical, Adopted Values, My Drawer** (user favourites); entries include definitions/formulas (e.g., c, μ0, ε0, Z0, G, h, ħ, mP, lP, tP; e, Φ0, G0, KJ, RK, μB, μN; α, R∞, a0, me, μe, mμ, μμ, mτ, mp, μp, mn, μn; NA, mu, F, R, k, Vm, σ; KJ−90, RK−90, gn) (p. 191–192). |
| Constant ops | View value & `T > [Description]`; edit value (≤15 significant digits stored; Syntax/Math errors); `T > [Initialize] > [Selected Constant]/[All]`; `T > [Store Const. as Variable]` → dialog of unit/name then alpha variable letter; `T > [Store in My Drawer]`; delete from My Drawer (Selected Constant / All) (p. 193–194). |
| Persistence | Edited atomic weights/constants survive OS updates; reset via Initialize functions (p. 188). |
| Data | DBASE group: `Periodic`, `Adopted`, `Atomic`, `Electoro` [sic, main-memory name], `Physico`, `Univers`, `User` (p. 247, 264). |
| Exam Mode | Database app disabled in all exam modes (IB, Portugal, UK, Texas; likely NL) ([TP-2.10]). |

### 4.17 Prob Sim (pp. 195–199)

| Aspect | Details |
|---|---|
| Simulations (6) | Coin Toss, Dice Roll, Spinner, Marble Grab, Card Draw, Random Numbers (Random Integers) (p. 195). |
| Tabs | **Probability** (type list) → **Setup** → **Result** (one-way; `◀`/BACK returns to Setup with delete-results confirmation) (p. 195–197). |
| Trials | `# of Trials` integer 1–999 (p. 195). |
| Per-type settings | Coin Toss: Coins 1/2/3. Dice Roll: Dice 1/2/3; Die Sides 4/6/8/12/20. Spinner: Sections 2/3/4–8. Marble Grab: Marble Types 2–5 (A…E); Replacement On/Off. Card Draw: Decks 1/2/3; Deck Size 32/52; Replacement On/Off. Random Numbers: # of RanNums 1–6; Range Start 0/1–98; Range End 1–40–99; Repeat On/Off (repeat-off requires range size > # of numbers) (p. 195–196). |
| Common settings | Refresh Freq (After 1 Trial / After 20 Trials / After 50 Trials / After Last Trial); Random Seed 1–99999; `T > [Initialize]` restore Setup defaults (p. 196). |
| Bias | Coin Toss / Dice Roll / Spinner: `T > [Bias]` — Weight 0–999 (default 1) and Prob (4 dp), interlinked recalculation; Marble Grab: counts per marble type 0–999 (default 10); `T > [Initialize]` resets (p. 197). |
| Result tab | Table and/or bar-chart graph or Graph+Table (`T > [Results Display]`; Coin/Dice/Spinner/Marble only). `OK` re-runs same trial count; typing number or `T > [Increase trials (n)]` runs extra trials; `T > [Store]` saves to list variables (Card Draw rank & suit stored separately; A=1, J/Q/K=11/12/13; suits 1–4; duplicate destination → "Data is in use"); `T > [Delete]` clears results; `T > [Trace]` on graph shows bar frequency & probability (p. 196–199). Card Draw and Random Numbers have no graph (p. 198). |
| Settings | `Maximum Scale` On/Off◆; `Animation` On◆/Off (pre-result animation) (p. 199, 267). |
| Exam Mode | Prob Sim disabled in all exam modes ([TP-2.10]). |

### 4.18 E-CON5 (Data Logger Controller) (pp. 200–245)

**Purpose:** controller/data-analysis app for the **CMA CLAB** data-logger interface (connected via 2.5 mm plug cable — included in optional **SB-2000** kit with USB cable). CLAB has 3 sensor terminals (CH1–CH3, CMA "BT" analog sensors and some Vernier sensors) plus a built-in 3-axis accelerometer ±20 m/s² (default) or ±40 m/s². CLAB firmware must be current. App added in **OS 2.10** (p. 200–205; [TP-2.10]).

| Aspect | Details |
|---|---|
| Tabs | **Preparation** (top screen) ↔ **Analysis** (graph screen / table screen). Tabs do not appear while measurement is running; tabs cannot be hidden in E-CON5 (p. 10, 201, 203). |
| Top screen | Row 1 = "Acc" (enabled accelerometer axes X/Y/Z or None) + Start-measurement and Graph buttons (via OK on row 1 opens Setup menu); rows CH1–CH3 sensor live values; rows A-X/A-Y/A-Z if enabled. Icons at row left show graph line style/colour + sensor status (auto-recognised vs manually specified; red model number if setup's auto sensor is not connected). Status bar shows highlighted-row info; highlighting CH row shows sensor name (p. 201, 205, 208–209). |
| Setup menu (OK on row 1) | `[Accelerometer]` (A-X/A-Y/A-Z on/off), `[Measurement Method]`, `[Setup Memory]`, `[Sensor Information]` (CH1–3 model/name or "Custom"; accelerometer axis status), `[CLAB Version]` (p. 205–207, 209). |
| Channel TOOLS menu | `T > [Sensor Menu]` → `[Library]` (CMA sensor list, type-to-filter), `[Custom Sensor]`, `[Select Range]` (measurement range & display unit), `[Remove Sensor]`, `[Information]`; `T > [Decimal Digits]`; `T > [Edit Value] > [New Value]/[Reset Value]/[Reset to Zero]` (offset/tare); `T > [Line Style]`, `T > [Line Color]` (p. 206, 209–210, 219–221). |
| CLAB modes | **Connected**: calculator controls CLAB; real-time graph updates for low rates / Manual / Interval; data saved in calculator memory. **Standalone**: setup uploaded to CLAB; disconnect cable; CLAB measures alone (data stored in CLAB memory), reconnect and choose `[Get measured data.]` to download (p. 210–211, 237–241). |
| Measurement types | **Time-based** (duration + frequency + samples; ends automatically); **Manual** (Connected only: user presses OK per sample; optional 1–3 manual entries per sample with Quantity/Unit/Digits); **Interval** (Connected only: time between threshold crossings on CH1–3; Flank Rise-Rise◆, Fall-Fall, Rise-Fall, Fall-Rise, Both; Repeat Off◆/On) (p. 211–215). |
| Time-based items | Unit: msec/sec◆/min/hour and /msec//sec◆//min//hour (changing unit rescales number); Duration 10 s◆; Frequency 1/s◆; Samples 11◆ (editing any one recalculates the third); Trigger: Connected → None◆, CH1/CH2/CH3 (with Level, Direction Up/Down/Both◆), [OK], Countdown (1–3599 s, default 10 s); Standalone → CH1/2/3 or CLAB button◆ (forcibly start via CLAB power button) (p. 211–213). |
| Manual items | Samples 10◆; Input None◆/1–3 Entries; Quantity (≤8 chars, default q1–q3), Unit (≤8 chars, u1–u3), Digits 0–7 (default 2) (p. 213–214). |
| Interval items | Samples 10◆; Source (CH1/2/3; "None" in red if no valid sensor/range); Threshold (default 50% of range); Flank; Repeat (p. 214–215). |
| Measurement control | Start from top-screen button or `T > [Start Measurement]` on Analysis tab (previous data overwritten); `AC` interrupts → dialog "Measurement is interrupted. Save measurement data?" [Yes]→graph / [No]→top; when complete Analysis tab graph appears automatically (p. 203–204). |
| Real-time guidance | Real-time graph possible ≤400/s (1 sensor), ≤200/s (2), ≤100/s (3); otherwise graph shown after completion (p. 244). |
| Setup memory | Always-current setup = sensor assignment + accelerometer enable + measurement-method settings + graph settings; saved/recalled as files (≤8 chars; `T > [Open Memory]`, `T > [Information]`, delete, initialize); recall asks "Clear current setup?"; files `.s4t` in Storage `E-CON5/setups` (p. 207–208, 215, 245). |
| Custom sensor | Create from Properties screen: Calibration, Name, Type (`0–5 V`), Quantity, Unit, Minimum, Maximum, Digits, Convert (`y=ax+b`, `y=ax²+bx+c`, `y=a·ln x+b`, etc. — full list partially in screenshots), 2-point (or 3-point) calibration capturing live voltage vs entered quantity; use/edit/unassign/delete; saved `.s4n` in `E-CON5/sensors` (p. 216–219, 245). |
| Analysis: graphs | Standard graphs auto-created per measurement: CH1–CH3, A-X/A-Y/A-Z, Manual1–3; up to **3 custom graphs** (Custom 1–3) overlaid/selected via PAGE UP/DOWN; standard/custom graph fixed names (custom defaults colours Black/Blue/Red) (p. 222, 228–232). |
| Analysis: table | Table screen of samples; select columns/all cells (`TAB ◀` on leftmost column selects all); tools: Save Format (List/CSV), Start Measurement, Advanced Function > Ball Bounce (p. 223–224). |
| Graph analysis | `T > [Analyze Graph]`: **Trace** (points, value readout), **Average** (mean over interval between two selected points), **Change in values** (ΔX/ΔY over interval), **Slope** (tangent at a data point, slope value; smoothing applied), **Signed area sum** (integral/area over interval), **Fit** (choose function: Linear through origin y=a·x; Linear y=a·x+b; Quadratic; Exponential y=a+b·c^x; Sine y=a·sin(b·x+c)+d; interval adjustable; `T > [Information]` shows coefficients) (p. 224–227). |
| Graph View | `T > [Graph View]`: Name (≤8 chars, status bar), X-axis (standard: Time unit ms/s◆/min/hour, or Index(n) for Manual/Interval; custom: Assign Variables + unit), Min/Max (X −360,000…360,000; Y −100,000…100,000; `AC` resets defaults), Order (Manual/Interval only: By time / By value◆), Y-axis assign (custom), Style, Color, Y2-axis (custom only; second trace), Grid On◆/Off (p. 228–231). |
| Custom graph data | Assignable X/Y/Y2 variables: CH1–3 q(u); A-X/A-Y/A-Z; Man1–3; CH1–3 dq/dt; v(m/s) (motion sensor BT55i; ≥2 BT55i sensors); CH1–3 d²q/dt²; a(m/s²) (≥2 BT55i); Sum of A-(X,Y,Z) (≥2 axes enabled) (p. 230–231). |
| Saving data | From graph screen (current graph's trace) or table screen (all columns or specific: all/single cell → all; leftmost column only → X only; other column → X + that column). `T > [Save Format] > [List]`: Overwrite from List 1 or Select First List; >999 samples warning and truncation. `T > [Save Format] > [CSV]`: filename ≤8 chars; first row = quantity/unit headers (e.g. `t(s)`, `T(°C)` — special symbols may not display on PC); delimiter/decimal from System CSV Format; saved to `E-CON5/exports` (p. 232–234, 245). |
| Ball Bounce | `T > [Advanced Function] > [Ball Bounce]` (from table screen); requires CMA **BT55i motion sensor on CH1** and measurement preset (Connected, Time-based, 5 s, 30/s, 151 samples, Trigger [OK]); enter ball mass in kg; select graphs (Distance/Velocity/Acceleration) — at least one; overwrites Lists 1–9 (t(s), x(m), t(s), Alt(m), v(m/s), a(m/s²), Ep(J), Ec(J), EM(J)) with sub-names and reconfigures Statistics Graph1–3; launches Statistics app for analysis (p. 234–237). |
| Limits (Appendix) | Duration ≤162,000 s (45 h); Frequency: 1 sensor 100,000/s; 2: 50,000/s; 3: 15,000/s; BT55i: 1→100/s, 2→20/s, 3→5/s; count-function sensor 2,500/s; pitch sensor 100/s; accelerometer 800/s; Samples ≤30,000; if actual sensors differ from setup, warning dialog auto-adjusts frequency (p. 243–244). |
| Data storage | Main memory `E-CON5` group: Channel1–3, ChannelX/Y/Z, GraphAX/AY/AZ, GraphCH1–3, GraphCu1–3, GraphMa1–3, measpost, measure, samples (huge sample counts → `sample.dat` in Storage `E-CON5` folder). Storage hierarchy: `E-CON5/exports/*.csv`, `E-CON5/sensors/*.s4n`, `E-CON5/setups/*.s4t`, plus `sample.dat` (p. 244–245). |
| Error messages | `CLAB is not connected.`; `Measurement is interrupted. Save measurement data?`; `Data Reading ERROR`; `Can't save file.`; `Can't save sensor.`; `Invalid Type`; `Nothing to measure. No sensor detected.`; `Nothing to measure. No sensor detected. No entry defined.`; `No interval source specified.`; `Unavailable interval source.`; `Calibration failed.`; `Nothing to download. No samples available in CLAB.`; `Measurement ERROR / Downloading ERROR`; `Screen Receiver Mode!` (cannot delete setup/custom sensor while Screen Receiver active) (p. 241–243). |
| Exam Mode | Availability of E-CON5 in each exam mode not stated in manual; TI-Planet could not test (⚠ unverified) ([TP-2.10]). |

### 4.19 Memory (pp. 246–250)

| Aspect | Details |
|---|---|
| Tabs | **Main Memory** (start) ↔ **Storage Memory** (`▶`/`◀`) (p. 246). |
| Main Memory tab | Tree of named data groups/files: ALPHA MEM, CONICS, DIST, DYNA MEM, EQUATION, FINANCE, LISTFILE, LIST n / LIST n (ANS), LISTFILE n, MAT_VCT (MAT n, VCT n, ANS), NUMINEQ (fx-CG100 only), RECURSION, SETUP, STAT, SYSTEM (OS + shared data: clipboard, calculation history, etc.), S-SHEET (`_SETTING`, SHEET, named sheets), TABLE, Y=DATA, 3DGRAPH, DBASE (`Periodic`, `Adopted`, `Atomic`, `Electoro`, `Physico`, `Univers`, `User`), E-CON5, GEOM (`@IMAGE`, named files), PROBSIM (p. 246–247). |
| Main Memory tools | `T > [Backup] > [Save Backup Data]` → **BACKUP.g4m** (fixed name, choose folder ROOT or other); `[Load Backup Data]` (folder picker, overwrite confirmation); `T > [Save As]` specific data/group → `.g4m` (≤8-char name); `T > [Delete]` (confirmation) (p. 247–248). |
| Storage Memory tab | Files/folders with extensions: `.g4m` (main-memory data), `.g4p` (screen capture; also Geometry w/ background), `.bmp`, `.g3p` (earlier colour-graph captures), `.py`, `.csv`, `.s4n` (custom sensor), `.s4t` (E-CON5 setup), `.dat` (E-CON5 large result); other extensions listed but unsupported (deletable). Folder icons (p. 248). |
| Storage constraints | ≤200 files displayed per folder; nesting displayed up to 3 levels (deeper folders moved to `SAVE-F` on USB disconnect); filenames 8.3, allowed single-byte chars `A–Z a–z 0–9 ! # $ % , ( ) + – . ; = @ [ ] ^ _ \` space`; case-insensitive; long names abbreviated `~1` and extensions >3 chars trimmed (p. 248–249, 264). |
| Storage tools | `T > [Load]` (g4m → Main Memory; confirmation only for select types: DYNA MEM, LIST n, LISTFILE n, MAT n, VCT n, Spreadsheet data, DBASE-group data, GEOM-group data; other groups always silently overwritten: ALPHA MEM, CONICS, DIST, EQUATION, FINANCE, NUMINEQ, RECURSION, SETUP, STAT, SYSTEM, `_SETTING`, TABLE, Y=DATA, 3DGRAPH, PROBSIM); failure cases: Low Battery, Memory Full, Too Much Data, Invalid Type; `T > [Folder] > [Make Folder]/[Rename Folder]` (≤8 chars); `T > [Detail]` (info; ▶ image preview for g4p/g3p; ▲▼ scroll next file detail); `T > [Delete]`; "Complete!" message (p. 249–250). |

### 4.20 System (pp. 251–254)

| Aspect | Details |
|---|---|
| Manager menu items | Reset, Version, Language, Country (fx-CG100 only), Display Settings, Power Properties, Battery Settings, CSV Format, Capture Format, User Name (p. 251–254). |
| **Reset** | `[Settings]`: resets Main Memory `SETUP` contents + System settings (CSV Format; note: the manual's reset table lists CSV Format/FORMAT etc. — see table p. 251); `[Main Memory]`: deletes all main-memory data + SETUP; `[Storage Memory]`: erases all storage data; `[Main&Storage]`: both + SETUP; `[Initialize All]`: both + SETUP + Display Settings, Auto Power Off, Battery Settings, CSV Format, Capture Format → triggers full first-run setup wizard (p. 251). Confirmation dialogs for each. |
| **Version** | Shows OS version screen; `T > [OS Update]` item available there (p. 252). |
| **Language** | Picker of display languages (6 in v2.20) (p. 252; [TP-2.20]). |
| **Country** (fx-CG100 only) | International◆ / Portugal / United Kingdom / United States; affects HOME arrangement, CATALOG order/content, Exam Mode availability (p. 252). |
| **Display Settings** | Brightness via `◀`/`▶` (1–3 range in HW p. 16: Brightness 1 … Brightness 3) (p. 252). |
| **Power Properties** | Auto Power Off: 10 Min. / 60 Min.◆? (manual lists no default diamond here ⚠); Backlight: 30 Sec. / 1 Min. / 3 Min. (p. 252–253). |
| **Battery Settings** | Alkaline batteries / Ni-MH; warning message + confirmation; must be re-set after replacing batteries (p. 253). |
| **CSV Format** | Separator: Comma / Semi-Colon; Decimal Separator: Period / Comma (cannot be Comma if Separator is Comma); **Import Sub Name**: On / Off (include SUB row on Statistics List Editor export/import; added 2.10) (p. 253). |
| **Capture Format** | Memory (`.g4p`) / Bitmap (`.bmp`) (p. 254). |
| **User Name** | User name ≤19 chars; Organization ≤19 chars; shown on power-off screen; device **ID** displayed at bottom; `T > [Delete All]` clears (p. 254). |

### 4.21 Exam Mode (fx-CG100 pp. 255–258; fx-1AU GRAPH pp. 259–261)

| Aspect | Details |
|---|---|
| Modes | **fx-CG100:** IB, The Netherlands, Portugal, United Kingdom, Texas (USA) when Country = International; otherwise only IB + that country's mode (p. 255). **fx-1AU GRAPH:** single mode (IB-type) with green boundary & icon (p. 259–261; [TP-2.10]). **Graph Math+:** single French mode derived from IB, permitting Num Ineq, prime factorisation, Python ([TP-2.10]). |
| Manager menu | `[Enter Exam Mode]`, `[Exam Mode Help]` → `[Apps & Functions]` (per-mode restriction viewer) and `[How to Exit]`, `[Elapsed Time]`, `[Re-Enter Exam Mode]`, `[Unlocked Exam Mode]` [sic], `[Unlock Exam Mode]` (p. 255–258). |
| Entering | Enter Exam Mode → pick mode → "Enter Exam Mode?" dialog → OK; non-IB modes show an extra warning (IB examinees should cancel and choose IB); "Entering Exam Mode." ~3 s; cannot switch directly between modes (exit first) (p. 256–257). |
| Entry effects | Main memory backed up; restored on exit; data created during exam deleted on exit (p. 255). Only these settings are saved/restored: **Angle, Complex Mode, Display, Fraction Result, √π Result, ×10ˣ Key, Show Option Numbers, FORMAT Key, pinned input history, Q1Q3 Type, Language, Country, Battery Settings**; forced during exam: Auto Power Off = 60 Min., User Name/Organization blank, **√π Result Off (Netherlands only)**; all restored on exit (p. 255). |
| Visual identity | Screen boundary colour + flashing flag icon top-right: **IB green, Netherlands yellow, Portugal blue, UK magenta, Texas cyan**; flashing slows after ~15 min; icon letters/flags: IB "R", Portugal "P", UK "R", Texas "T", Netherlands "N" ([TP-2.10]; manual p. 256). |
| Power/backlight | Auto Power Off fixed ~60 min; after ~30 s idle backlight dims to darkest setting but never turns off (faster battery drain); fresh batteries recommended (p. 256). |
| Timer resets | Elapsed time resets by RESTART button, removing batteries, deleting main-memory data, or re-entering exam while already in it (p. 256). |
| State retention | Power off/on → still in exam, data retained. RESTART / battery removal / delete main memory → still in exam, exam data NOT retained: it re-enters the backup state (p. 257). |
| Re-enter | Discards exam input/settings and returns to state at first entry (only Battery Settings kept); ~3 s "Re-Entering Exam Mode." + auto restart (p. 257). |
| Exits (3 ways) | (1) **Connect to computer via USB** → "Select Connection Mode" → `[USB Flash / Unlock Exam Mode]` → "Preparing USB" → on PC open calculator drive and copy or delete any file → terminate/eject connection → calculator restarts automatically and exits exam, restoring pre-exam state (p. 257). (2) **~12 hours elapsed** → turning on exits automatically (pressing RESTART or replacing batteries before turning on re-enters even if 12 h passed) (p. 257–258). (3) **Connect to another calculator** via 2.5 mm cable: locked calculator A shows `[Unlocked Exam Mode]` → OK; unlocked calculator B → Exam Mode → `[Unlock Exam Mode]`; "Complete!" → A restarts and exits with data restored; works across models with exam mode (p. 258). |
| Python in Exam Mode | Filenames ≤5 chars lowercase alphanumeric; `.py` files stored in **Main Memory**; low capacity → "Memory ERROR" (p. 255). |
| Restrictions per mode (fx-CG100, OS 2.10 table) | Rows marked ✓ allowed, ✗ disabled ([TP-2.10]): |

| Feature | IB | Portugal | UK | Texas | Netherlands |
|---|---|---|---|---|---|
| Inequality graphs (Graph&Table) | ✓ | ✓ | ✓ | ✗ | (not in 2.10 table) |
| Num Ineq app | ✗ | ✓ | ✓ | ✗ | ⚠ |
| Prime factorization | ✗ | ✓ | ✓ | ✗ | ⚠ |
| 3D Graph app | ✗ | ✓ | ✓ | ✗ | likely ✗ ([TP-2.10] analogy) |
| Python app | ✗ | ✓ | ✗ | ✗ | likely ✗ |
| Vector calculations | ✗ | ✓ | ✓ | ✗ | likely ✗ |
| Geometry app | ✗ | ✗ | ✓ | ✗ | likely ✗ |
| Database app | ✗ | ✗ | ✗ | ✗ | likely ✗ |
| Prob Sim app | ✗ | ✗ | ✗ | ✗ | likely ✗ |
| Exact √/π (QPiRac) results | ✓ | ✓ | ✓ | ✓ | ✗ (forced √π Result Off) |

Other likely-affected features per TI-Planet's fx-CG50 analogy: unit conversions, E-CON5 [unverified]. Exact authoritative list is shown in-app by `Exam Mode Help > Apps & Functions` (p. 255) — the manual does not tabulate them.

| fx-1AU GRAPH differences | Single mode; green boundary; same backup/restore, saved-settings list (no Netherlands √π rule), 60-min auto power off, dim backlight, 12 h/USB/2.5 mm exits; no Country setting (p. 259–261). |

---

## 5. Data and file formats; interoperability

### 5.1 File formats and where they live

| Extension | Name / content | Produced by | Stored in | Consumed by | Notes |
|---|---|---|---|---|---|
| `.g4m` | Main-memory data container (single item, group, or full backup `BACKUP.g4m`) | Memory app (Save As / Backup), @MainMem via USB | Storage Memory; also `@MainMem/<group>/<name>.g4m` on calculator drive | Memory Load; USB `@MainMem` injection | Loading always overwrites some groups, asks confirmation for others (p. 249) |
| `.g4p` | 16-bit screen capture (native format) **or** Geometry file with embedded background image | Screen capture (Capture Format = Memory◆); Geometry Save As with image | Storage `Capt/` (captures) or user folders | Graph window `Background (Graph)`; Geometry Open (background or file); Memory Detail preview; PC transfer | 16-bit colour; default capture format (p. 14, 168, 248, 271) |
| `.bmp` | 16-bit bitmap screenshot | Screen capture (Capture Format = Bitmap) | `Capt/` | PC viewers/transfer only | Not usable as calculator background; 20-slot limit shared per format name `Capt01`…`Capt20` (p. 14, 254) |
| `.g3p` | Screen image from earlier colour-graph Casio models | (inherited from older models) | Storage | Background image (Graph/Geometry); Memory Detail preview | Readable only; not writable by CG100 captures (p. 168, 248) |
| `.py` | MicroPython script, ASCII, CR+LF, 2-space indent, ≤300 lines × 255 chars | Python app / external editor via USB | Storage Memory (Main Memory in Exam Mode) | Python Editor/Shell | 8.3 filename on calculator; non-ASCII names unrecognised (p. 143–144, 255) |
| `.csv` | Tabular data, delimiter Comma or Semi-Colon, decimal Period or Comma, CR/LF/CRLF | Statistics List Editor, Spreadsheet, Calculate Matrix tab, E-CON5 | Storage Memory (E-CON5: `E-CON5/exports/`) | Statistics List Editor, Spreadsheet, Calculate Matrix tab; PC | 8-char filename; limits: matrix 999×999, list/sheet 26 cols × 999 rows ("Invalid Data Size"); fractions exported as `=2+3/4`; √/π as decimal; imaginary parts dropped; first-row string cells may be treated as SUB header depending on `Import Sub Name` (p. 253, 296–299) |
| `.s4n` | E-CON5 custom sensor definition | E-CON5 | `E-CON5/sensors` | E-CON5 channels | Invalid-content error "Invalid Type" (p. 242, 245) |
| `.s4t` | E-CON5 saved setup (sensors + measurement method + graph settings) | E-CON5 Setup Memory | `E-CON5/setups` | E-CON5 recall | (p. 245) |
| `.dat` (`sample.dat`) | E-CON5 huge measurement result | E-CON5 | `E-CON5/` | E-CON5 | Created only for extremely large sample counts instead of main-memory `samples` (p. 245) |
| `.g3a` | Prizm/CG add-in binary | — | root of storage | **not officially supported** on stock OS; only via MPM jailbreak (2.00 / patched 2.20) | [PLAT] §9 |
| folders | `Capt`, `E-CON5/{exports,sensors,setups}`, user folders, `@MainMem`, `SAVE-F` | Auto/user | Storage | | nesting up to 3 levels, 200 files/folder displayed; `SAVE-F` receives unsupported/too-deep files on USB disconnect (p. 249, 263–265) |

### 5.2 Main Memory ↔ `@MainMem` mapping (USB calculator drive)

- On USB connect, Main Memory is mirrored into `@MainMem` on the calculator drive; on disconnect the calculator **updates Main Memory from `@MainMem`** (deleting `@MainMem` initialises all main memory; files unsupported go to `SAVE-F`; oversized data → "Memory ERROR" and no update; up to 3 folder levels processed) (p. 263–265).
- `@MainMem` folder → file names (p. 264): `@3DGRAPH/3DGRAPH.g4m`; `@GEOM/@IMAGE.g4m` + named files; `@DBASE/{Adopted,Atomic,Electoro,Periodic,Physico,Univers,User}.g4m`; `@E-CON5/*.g4m` (Channel*, Graph*, measpost, measure, samples); `@PROBSIM/PROBSIM.g4m`; `LISTFILE/FILEx.g4m, LISTxx.g4m, LISTANS.g4m`; `MAT_VCT/MATx.g4m, MATANS.g4m, VCTx.g4m, VCTANS.g4m`; `SSHEET/_SETTING.g4m, SHEET.g4m, <name>.g4m`; ROOT: `ALPHAMEM.g4m, CONICS.g4m, DIST.g4m, DYNAMEM.g4m, EQUATION.g4m, FINANCE.g4m, NUMINEQ.g4m, RECUR.g4m, SETUP.g4m, STAT.g4m, SYSTEM.g4m, TABLE.g4m, Y=DATA.g4m`.
- Root of calculator drive also shows `Capt/`, `module.py` (auto-created) and other storage files (p. 263).

### 5.3 USB connection modes (Select Connection Mode dialog)

The calculator presents a mode dialog when a USB data connection is made to a PC (unless busy/calculating — the spinner or a flashing graph/figure must finish first) (p. 262–263):

| Mode | Behaviour | Source |
|---|---|---|
| **USB Flash** | Storage Memory mounts as a read/write USB drive ("calculator drive"); copy/delete files and folders; Main Memory synced via `@MainMem` at disconnect ("Updating Main Memory" → "Complete!"); never format the drive from PC | p. 262–265 |
| **OS Update** | Used by Casio OS updater; calculator shows "Receiving…" then "Updating…" | p. 263; [OS-UK] |
| **Screen Receiver** (2.10+) | Clones display to Casio Screen Receiver (Win 3.02 / Mac 3.03a); deleting E-CON5 files blocked while active ("Screen Receiver Mode!") | [TP-2.10]; p. 243, 307 |
| **USB Flash / Unlock Exam Mode** | Shown when in Exam Mode; PC drive access to any file (copy **or delete**) and disconnect terminates connection → calculator restarts and exits Exam Mode | p. 257 |

- Notes: "Storage Memory Full" on connect if the `@MainMem` copy can't fit (delete storage files); first copy to drive may take minutes while storage optimization runs; PC sleep can drop the link; on Windows use "Safely Remove Hardware", macOS drag to Trash (p. 263, 265).
- **2.5 mm ("3-pin") port:** E-CON5 CLAB cable (p. 200); exam-mode unlock between two calculators (p. 258). No calculator-to-calculator data transfer or Link app on this generation ([TP-2.10]; hpmuseum forum). Cable for 2.5 mm use is in optional SB-2000 (USB + 2.5 mm cable) (p. 200, 258). ⚠ "Link status" in the sense of a data-transfer handshake does not exist; the only "link" UI is the E-CON5 connection status ("CLAB disconnected", top-screen live values) and the Exam Mode unlock screens.

### 5.4 Data interoperability between apps

| From → To | Mechanism | Source |
|---|---|---|
| Graph&Table ⇄ Dyna Graph | Shared 20-slot Function tab (same functions appear in both) | p. 77, 93 |
| Graph&Table functions → Calculate | `V > [Function]` recall (not linear-template functions) | p. 19–20 |
| Graph&Table functions → Equation Solver | `T > [Recall]` on Eq line | p. 121 |
| Statistics regression → Graph&Table | `T > [Save Function]` (empty slot only) | p. 37 |
| Statistics results → Lists | Save Residuals in List; Save Result in List (empty list only); Pi chart Save % in List; Prob Sim Store → lists | p. 37, 43, 50, 52, 197–198 |
| Statistics/Graph/Table data → Lists | Graph&Table/Recursion `T > [Store List]` (column → list) | p. 90, 115 |
| Spreadsheet ↔ Variables | `T > [Memory] > [Store]/[Recall]` Alpha/List/File/Matrix/Vector | p. 68–69 |
| Spreadsheet → CSV; Lists/Matrix → CSV | CSV export/import | p. 68, 296–299 |
| Geometry animation table → Lists / Spreadsheet file | `T > [Store] > [List]/[Spreadsheet]` | p. 186–187 |
| Database periodic table → Spreadsheet file; constants → alpha vars | `T > [Store]` | p. 189–190, 191, 193 |
| E-CON5 → Lists / CSV → Statistics/Spreadsheet; Ball Bounce auto-configures Statistics Graph1–3 | `T > [Save Format]`, Ball Bounce | p. 232–237 |
| Calculate ↔ Graph&Table | Clipboard paste on Graph tab (`SHIFT+.`) graphs copied f(x)/y=f(x) expression | p. 89 |
| Any app → clipboard → any app | Copy/Cut (`SHIFT+0`, OK) / Paste (`SHIFT+.`) shared clipboard in SYSTEM group | p. 11, 246 |
| Graph/Geometry background images | `.g4p`/`.g3p` from Storage (`Background (Graph)`; Geometry Open) | p. 168, 271 |

---

## 6. Complete settings tree and Catalog summary

### 6.1 Settings (`S`) — global / common items

Types: **General** (most apps), **Graph** (Graph&Table and some in Recursion, 3D, Dyna, Conic, Statistics, Distribution, Financial, Geometry), plus app-specific groups (p. 266).

| Item | Type | Options (◆ default) | Page |
|---|---|---|---|
| Angle | General | Degree, **Radian◆**, Gradian (Geometry has no Gradian; Geometry default Degree) | p. 267, 159 |
| Complex Mode | General | **Real◆**, a+bi, r∠θ | p. 270 |
| Display | General | Fix0…Fix9; Sci1…Sci10; **Norm1◆** (abs(x)<10⁻² or ≥10¹⁰ → exp); Norm2 (abs(x)<10⁻⁹ or ≥10¹⁰); Engineer Symbol **Off◆**/On (m, μ, n, p, f, k, M, G, T, P, E) | p. 270 |
| Fraction Result | General | **Improper fraction◆** / Mixed fraction | p. 271 |
| √π Result | Specific (Calculate, Num Ineq, Equation) | **On◆** / Off (decimal only) | p. 271 |
| ×10ˣ Key | General | Power (= `/10^`); Sci Notation (exponential token); **Sci Notation (linear, auto-parentheses)◆** | p. 271, 21 |
| Show Option Numbers | General | **On◆** / Off (blind shortcuts still work) | p. 272, 13 |
| FORMAT Key | General | **Decimal◆ (toggle)** / Format Menu | p. 272 |
| Simplify | Specific (Calculate) | **Auto◆** / Manual (use ISimp) | p. 272 |
| ΣDisplay | Specific (Recursion) | On / **Off◆** | p. 271 |
| Table with Graph | Graph | On / **Off◆** | p. 267 |
| Show V-Win Settings | Graph | **On◆** / Off (skip View Window dialog on graph draw) | p. 268 |
| Coord | Graph | **On◆** / Off (show trace pointer coordinates) | p. 269 |
| Show Equation | Graph | **On◆** / Off (show equation at trace pointer) | p. 269–270 |
| Derivative | Graph | On / **Off◆** (derivative column in Table; derivative at trace pointer in Graph&Table & Conic if Coord On) | p. 271 |
| Grid | Graph | On / **Off◆** (Graph&Table; Geometry default Off) / **Line◆** (grid lines) | p. 269 |
| Axes | Graph | On / **Off◆*** / **Scale◆** (axes with scale) (*Geometry default Off) | p. 269 |
| Label | Graph | **On◆** (x-axis, y-axis, origin labels) / Off | p. 269 |
| Graph Simultaneously | Graph | On (all at once) / **Off◆** (individually) | p. 270 |
| Draw Type | Graph | **Connect◆** / Plot | p. 270 |
| Plot/Line Color | Graph | Black, Blue, Red, Magenta, **Green◆**, Cyan, Yellow (trace/sketch points & lines) | p. 270 |
| Sketch Line | Graph | **Normal◆**, Thick, Broken, Dot, Thin | p. 270 |
| Ineq Region Type | Graph | Intersection / **Union◆** | p. 271 |
| Background (Graph) | Graph | **None◆** / Open (choose `.g4p`/`.g3p`) | p. 271 |
| 3D Axes | 3D Graph | **On◆** / Off | p. 268 |
| Box | 3D Graph | **On◆** / Off | p. 268 |
| 3D Label | 3D Graph | **On◆** / Off | p. 268 |
| View Window | Statistics | **Auto◆** / Manual | p. 268 |
| Q1Q3 Type | Statistics | **Standard◆** / OnData | p. 268 |
| Sub Name | Statistics | **On◆** / Off (List Editor SUB row) | p. 268 |
| List File | Statistics | **File1◆** … File6 | p. 269 |
| Auto Recalculation | Spreadsheet | **On◆** / Off | p. 266 |
| Edit Box Shows | Spreadsheet | **Formula◆** / Value | p. 266 |
| Cursor Moves | Spreadsheet | **Down◆** / Right | p. 266 |
| Payment Point | Financial | Beginning / **End◆** | p. 266 |
| Number of Days/Year | Financial | **365◆** / 360 | p. 266–267 |
| Interest Paid | Financial | **Annually◆** / Semi-annually | p. 267 |
| Maximum Scale | Prob Sim | On / **Off◆** | p. 267 |
| Animation | Prob Sim | **On◆** / Off | p. 267 |
| Looping | Dyna Graph | On / **Off◆** | p. 267 |
| Locus | Dyna Graph | On / **Off◆** | p. 267 |
| Processing Speed | Dyna Graph | High / **Normal◆** | p. 267 |
| Angle Unit | Geometry | **On◆** / Off (show angle units) | p. 269 |
| Length Unit | Geometry | mm, cm, m, km, in, ft, yd, mile; **Off◆** | p. 269 |
| Grid Space | Geometry | 0.01 … **1◆** … 1000 (step 0.01) | p. 269 |

App-specific settings chapters repeat these as "specific to app": Spreadsheet (p. 76), Dyna Graph (p. 95), 3D Graph (p. 110), Financial (p. 158), Geometry (p. 187), Prob Sim (p. 199); 3D Graph node; E-CON5/Python/Base-N/Database/System/Memory have **no** additional `S` items documented (Distribution has none; its Color/DisplayZ/Tail are per-run Setup fields).

### 6.2 Catalog (`C`) structure

- Top level: **category list** (order depends on Country; contents differ per category by Country except All) + **[All]** (alphabetical, A–Z; entries shown in linear syntax; press letter keys to jump) + **[History (Pin)]** (last **10** catalog-entered functions/commands; pin/unpin with `TOOLS` to keep at top) + **[Variable Data]** (app-stored values) (p. 252, 273–274).
- Python and Base-N substitute their own app-specific catalogs (p. 12, 126, 145).
- Appendix category list (pp. 274–295; International order) and representative items:

| Category | Representative contents | Pages |
|---|---|---|
| **Function Analysis** | 1st Derivative `d/dx(f(x),a)`, 2nd Derivative `d²/dx²(f(x),a)`, Integration `∫(f(x),a,b[,tol])` (tol default 1×10⁻⁵), Summation `Σ(f(x),x,a,b[,n])`, `SolveN(f(x)[=rhs][,x][,lo,hi])` (returns up to 10 solutions as list; "No Solution"/"More solutions may exist"), `Solve(f(x),initial[,lo,hi])` (single root), `Rmdr`, `Int÷`, Simplification `ISimp` (needs Simplify=Manual, Complex=Real; `Fraction ISimp [n]`), `FMin(`, `FMax(` | p. 274–277 |
| **Probability** | Factorial `!`, Permutation `P` (nPr), Combination `C` (nCr), `Ran#`, `RanInt#(n,m)`, `RanNorm#(σ,)`, `RanBin#(n,p)`, `RanList#(n[,a,b])`, `RanSamp#(List,n[,m])` | p. 276–277 |
| **Numeric Calc** | `GCD(n,m)`, `LCM(n,m)`, `Abs(n)`, `Int(n)`, `Frac(n)`, `Rnd` (round), `MOD(`, `MOD_Exp(`, … | p. 278–279 |
| **Vector** | `Vct`, `DotP(`, `CrossP(`, 2-vector `Angle(`, `UnitV(` | p. 279 |
| **Matrix** | `Mat`, `Mat n⁻¹`, `Det(`, `Trn(`, `Identity(`, `Augment(`, `Fill(m,Mat)`, `Dim(` / row-echelon commands | p. 280–281 |
| **Complex Number** | `Abs(`, `arg(`, `conj(`, `ReP(`, `ImP(`, `→r∠θ`, `→a+bi` | p. 281–282 |
| **Statistics** | `{}`, `List`, `Dim(`, `Fill(`, `Sum(`, `Prod(`, `Cuml(`, `Percent(`, `ΔList`, estimated x/y (regression), `StdDev(`, `StdDev_σ(`, `Variance(`, `Variance_σ2(`, `Mat→List(`, normal probability `P(t)`, `Q(t)`, `R(t)` (fx-1AU GRAPH lacks P/Q/R? — manual flags "Attention fx-1AU GRAPH Users" at p. 284–285) | p. 282–285 |
| **Distribution** | `NormPD(`, `NormCD(`, `InvNormCD(`, `tPD(`, `tCD(`, `InvTCD(`, `ChiPD(`, `ChiCD(`, `InvChiCD(`, `FPD(`, `FCD(`, `InvFCD(`, `BinomialPD(`, `BinomialCD(`, `InvBinomialCD(`, `PoissonPD(`, `PoissonCD(`, `InvPoissonCD(`, `GeoPD(`, `GeoCD(`, `InvGeoCD(`, `HypergeoPD(`, `HypergeoCD(`, `InvHypergeoCD(` | p. 285–288 |
| **Angle/Coord/Sexa** | `°`, `r` (radians), `g` (gradians), `Pol(x,y)`, `Rec(r,θ)`, degree-minute-second entry/conversion (`→DMS` etc.) | p. 289 |
| **Hyperbolic Calc** | `sinh(`, `cosh(`, `tanh(`, `sinh⁻¹(`, `cosh⁻¹(`, `tanh⁻¹(` | p. 289 |
| **Engineer Symbol** | Milli m (10⁻³), Micro μ (10⁻⁶), Nano n, Pico p, Femto f, Kilo k, Mega M, Giga G, Tera T, Peta P, Exa E | p. 290 |
| **Unit Conversions** (pre- and post-fix commands) | Categories incl. Length (fm, Å, μm, mm, cm, m, km, AU, pc, Mil, in…), Area, Volume, Time, Temperature, and more | p. 291 |
| **Variable Data** | Subgroups: **Statistics** (X, Y, Point Coordinates, Graph, Result > Test/Confidence Interval, Input), **Distribution** (p, xInv, x1InvN, x2InvN, zLow, zUp, …), **Table**, **Recursion**, **Equation** | p. 292–294 |
| **All > Symbol** | Symbols not in A–Z groups: comparison signs, set/list braces, angle, engineer symbols, degree/radian/gradian symbols, `~`, etc. | p. 295 |

> Note: Basic scientific functions (sin, cos, log, etc.) are reached inside the catalog under earlier categories that are not reproduced in the grouped appendix text excerpt (the appendix begins at Function Analysis, p. 274); the `All` alphabetical list is documented as containing every item and is identical across models/countries (p. 274).

---

## 7. Precision, ranges, priority and error tables (summary)

### 7.1 Calculation range & precision (p. 307)

| Property | Value |
|---|---|
| Calculation range | ±1×10⁻⁹⁹ to ±9.999999999×10⁹⁹ and 0 |
| Internal digits | **15** |
| Precision | Generally ±1 at the 10th significant digit per single calculation; ±1 at least-significant digit for exponential display; errors accumulate in chained calculations and near singular/inflection points |
| Display ranges | Norm1◆: exponential when abs(x)<10⁻² or abs(x)≥10¹⁰; Norm2: when abs(x)<10⁻⁹ or abs(x)≥10¹⁰; Fix0–Fix9; Sci1–Sci10 |
| Fraction display | Natural/linear result shown as fraction only if linear form ≤10 digits; improper/mixed counted with separator places (p. 18) |
| Statistic display | 10-digit mantissa + 2-digit exponent external (10+2) |

### 7.2 Key function input ranges (pp. 307–308, condensed)

| Function | Input range |
|---|---|
| sin x, cos x | Degree abs(x)<9×10⁹; Radian abs(x)<5×10⁷π; Gradian abs(x)<1×10¹⁰ (tan excludes poles 90(2n−1), π/2(2n−1), 100(2n−1)) |
| sin⁻¹, cos⁻¹ | abs(x)≤1; tan⁻¹ abs(x)<1×10¹⁰⁰ |
| sinh/cosh/tanh/sinh⁻¹ | abs(x)≤230.9516564 (sinh), abs(x)<1×10¹⁰⁰; cosh⁻¹ 1≤x<1×10¹⁰⁰; tanh⁻¹ abs(x)<1 |
| log, ln | 1×10⁻⁹⁹ ≤ x < 1×10¹⁰⁰ (complex args allowed) |
| 10ˣ | −1×10¹⁰⁰ < x < 100; eˣ −1×10¹⁰⁰ < x ≤ 230.2585092 |
| √x | 0 ≤ x < 1×10¹⁰⁰; x² abs(x)<1×10⁵⁰; x⁻¹ abs(x)<1×10¹⁰⁰, x≠0 |
| x! | 0 ≤ x ≤ 69 (integer) |
| nPr / nCr | 0≤r≤n, n<1×10¹⁰ integers; result range constraints |
| Pol(x,y), Rec(r,θ) | x²+y²<1×10¹⁰⁰; abs(r)<1×10¹⁰⁰; θ as trig |
| a°b′c″ | abs(a),b,c<1×10¹⁰⁰; 0≤b,c; sexagesimal display abs(x)<1×10⁷ |
| xʸ, ʸ√x | positive/negative base cases with y=n or odd-denominator rationals, bounds −1×10¹⁰⁰< y log x <100 etc. |
| GCD/LCM | integers with abs(a),abs(b)<1×10¹⁰ (GCD), 0≤a,b<1×10¹⁰ (LCM) |

### 7.3 Calculation priority sequence (p. 299–300)

1 Parentheses → 2 Type A functions (sin(), log(), d/dx(), prefixes List/Mat/Vct, composite functions yn, rn, Xtn, Ytn, Xn n=1–20) → 3 Type B postfix functions (x², x⁻¹, x!, °′″, °, r, g, engineering symbols) → 4 powers (^), roots → 5 fractions → 6 implied multiplication before π/memory/variable (2π, 5A) → 7 negative sign, Type C prefix functions (ΔList, base prefixes d/h/b/o) → 8 implied multiplication before Type A/C/parenthesis (2√3, A log(2)) → 9 nPr, nCr, ∠ → 10 metric conversion commands → 11 ×, ÷, Int÷, Rmdr → 12 +, − → 13 relational =, ≠, >, <, ≥, ≤ → 14 logical And / bitwise and → 15 Or, Xor, or, xor, xnor. Same-priority functions execute right-to-left. Example: `-2² = -4` (negation lower priority than x²); `×10ˣ` key mode changes results (`100÷2×10²` = 5000 in Power mode vs `100÷(2×10²)` = 0.5 in Sci Notation modes) (p. 300).

### 7.4 Error message categories (pp. 300–307)

| Category | Messages (non-exhaustive) |
|---|---|
| General calculation | Syntax ERROR; Math ERROR; Stack ERROR; Invalid Polar Form; Wrong argument; Non-Real ERROR; Can't Simplify; Can't Solve! Adjust initial value/limits and try again (shortened in 2.10); Time Out; Invalid Type |
| List/Matrix/Vector | Invalid list/matrix/vector; Dimension ERROR; (Input value must be integer / matrix / matrix or vector); Not Enough Elements; No Data |
| Equation app | Range ERROR; Circular ERROR; Invalid Graph Type; Can't Solve!; discriminant ERROR |
| Statistics | Condition ERROR; Dimension ERROR; Not Enough Elements; Out of Domain |
| Spreadsheet | Range ERROR; Circular ERROR; ERROR cell display |
| Memory | Memory ERROR; Memory Full; Too Much Data; Invalid Name; Invalid Type; Storage Memory Full; folder nesting / too many files; Data ERROR |
| Data communication | File System ERROR; Storage Memory Full; Screen Receiver Mode!; CSV error in row [A] or column [B]; Memory ERROR |
| 3D Graph | Input coefficient errors; Out of Drawing Range; NOT FOUND; COINCIDENT; Out of Range |
| Geometry | Range ERROR; Invalid … (selection/measurement errors) |
| Settings/Distribution/Financial/E-CON5 | Out of Domain; Invalid Setting; E-CON5-specific list in §4.18 (p. 241–243); Finance parameter errors |
| Other | No Data; Not Enough Elements (incl. all-zero frequency list); CSV error in row/column; Screen Receiver Mode! |

---

## 8. New-user onboarding, first-run flow, and notable usability affordances

### 8.1 Out-of-box / first-boot wizard

Batteries are shipped unloaded. Loading the 4 AAA cells (cover tab closes circuit) auto-turns on the calculator and lands in the **first-run setup wizard**; if not shown, press RESTART on the back (HW p. 7). The same five-screen wizard runs after RESTART and after System → Reset → **Initialize All** (p. 15, 251):

| Step | Screen | Choices / actions |
|---|---|---|
| 1 | **Language** | `OK` opens list; ▲▼ choose; `OK` confirms (6 languages in 2.20) (HW p. 8; [TP-2.20]) |
| 2 | **Country** (fx-CG100 only; skipped on fx-1AU GRAPH) | International◆ / Portugal / United Kingdom / United States (HW p. 8; p. 252) |
| 3 | **Display Settings** (brightness) | ◀ darker / ▶ brighter; progress to next with `TAB ▶` or ✔+OK (HW p. 8) |
| 4 | **Power Properties** | Auto Power Off: 10 Min. / 60 Min.; Backlight: 30 Sec. / 1 Min. / 3 Min. (HW p. 8–9) |
| 5 | **Battery Settings** | Alkaline batteries / Ni-MH; warning dialog + OK; `TAB ▶`/✔ completes → **HOME screen** appears (HW p. 9) |

- Replacing batteries later re-runs the same wizard (HW p. 12) — i.e., the wizard doubles as the "battery type changed" prompt.
- The wizard uses the same `TAB ▶` "next step" grammar as app tabs, with the progress arrow at the bottom-right (HW p. 8–9).

### 8.2 In-system onboarding and learning aids

| Affordance | Description | Page |
|---|---|---|
| **Get Started screen** | On HOME press `SETTINGS` → big QR code to `https://wes.casio.com/calc/cg/` (WES "Get Started" web page with user guides/videos), **8-char Calculator ID**, brightness adjust with ◀▶, BACK returns | p. 8 |
| **Status-bar help text** | Every highlighted menu item, row, button, or setting shows a one-line explanation in the status bar (throughout manual; e.g. p. 9, 201, 208) | p. 9 |
| **Step-wizard first lines + ✔ buttons** | Setup tabs start with a step line; pressing OK/Wizard line opens type chooser; ✔ row confirms; tabs guide Select → Setup → Results (Distribution, Equation, Num Ineq, Prob Sim, 3D, Conic, Recursion) | p. 9–10, 31, 55, 119, 122 |
| **Option numbers** | Every popup/dialog item numbered so users can key shortcuts directly; also work "blind" | p. 12–14 |
| **Input Descriptions** | Distribution: `T > [Input Descriptions]` explains parameters | p. 56 |
| **Geometry Key Help** | `0` or `T > [Key Help]` shows key map for geometry drawing screen | p. 187 |
| **Exam Mode Help** | Per-mode `[Apps & Functions]` restriction list and `[How to Exit]` | p. 255 |
| **Catalog syntax + history + pinning** | Catalog lists syntax for every item; last 10 used items in History, T pins favourites to top | p. 273 |
| **Catalog All A–Z jump** | Press ALPHA+letter to jump to entries starting with a letter | p. 273 |
| **In-context "Recall"** | Solver `T > [Recall]` pulls Graph&Table functions; Spreadsheet `T > [Grab]` picks cell refs live | p. 65, 121 |
| **Destructive-action confirmations** | Reset types, delete all, overwrite exclusions, "Clear current setup?", "Overwrite existing data?", "Delete Custom Graph?", etc. | p. 247, 249, 208 |
| **Failure/blocked feedback** | Capture-blocked icon, disabled option-number dimming, "Data is in use", "Too Many Functions", "Out of Drawing Range" dialog, "Storage Memory Full" | p. 14, 39, 94, 198 |
| **No demo/tutorial mode** | Manual does not describe any built-in tutorial/demo; onboarding is the wizard + Get Started screen + in-context help. Online emulators exist for classroom demos ([TP-2.10]) | — |
| **Online manual (v2.20 HTML)** | Same content as PDF, per-section pages, 3-level navigation; linked from QR Get Started | online manual index |

### 8.3 Usability affordances singled out by reviewers

- **FORMAT key beside EXE** toggles fraction↔decimal in one press (improvement over fx-991CW menu and CG50 S⇔D key) (Calculator Culture review transcript; p. 17–18).
- **EXE on a history result copies it** for reuse (replaces CG50's Shift+Clip→Copy→Paste dance) (Calculator Culture; p. 17).
- **History reuse**: edit an old line and EXE recalculates all subsequent lines automatically (p. 17).
- **Option numbers + numbered CATALOG categories + History/pinning** make the popup-menu UI fast (Calculator Culture; hpmuseum forum).
- **Dedicated PAGE UP/DOWN flow keys** speed list/spreadsheet navigation (hpmuseum forum).
- **DMS entry via SHIFT+`+`** (previously buried in OPTN menus) (hpmuseum forum).
- **Separate arrow keys** instead of CG50's rocker; **rounded keys** claimed to reduce key errors; higher-contrast key labels ([EDU]; Calculator Culture).
- **Base-N results always in all four bases**; **Distribution app list-mode convenience** (hpmuseum forum).
- **Battery type setting** (Alkaline vs Ni-MH) for accurate gauge (Calculator Culture; p. 253).

### 8.4 Known friction points / criticisms (avoid copying)

| Issue | Detail | Source |
|---|---|---|
| Unit conversion UX | Each conversion constant requires CATALOG → Unit Conversions → category → unit, repeated for both units | Calculator Culture; hpmuseum forum; p. 30 |
| Tab strip shows only 2 labels | In 3+ tab apps (pre-2.20 Finance), hidden tabs are not obvious; bottom strip consumes ~1/8 screen | [TP-2.20]; hpmuseum forum |
| Spreadsheet cell edit | Must use TOOLS > Edit > Cell (OK goes to stats setup instead); no direct type-to-edit from selected cell | hpmuseum forum; Calculator Culture |
| Spreadsheet missing functions | No financial/date functions, no conditional formatting (vs CG50) | hpmuseum forum |
| Python isolation | No access to calculator variables/lists/matrices; only file transfer | hpmuseum forum |
| Loss of Casio Basic, add-ins, eActivity, Plot Image, Link | Removes power-user workflows (KhiCAS, C.Basic, persistent program data) | [TP-2.10]; Calculator Culture; [PLAT] |
| Storage shrink | ~4.5 MB vs CG50 ~16 MB | [EGADGET]; hpmuseum forum |
| Nonlinear editing flow | Menus/popups increase key presses for some workflows vs CG50 soft keys | hpmuseum forum |
| 8.3 filenames / 8-char names everywhere | Setup, files, folders, list sub-names, graph names all ≤8 characters | p. 207, 248 |
| Manual quirks | e.g., p. 210 says "If Connected → Type fixed to Time-based" while p. 211 says Manual/Interval are Connected-only (likely should say Standalone); p. 255 "Unlocked Exam Mode" label inconsistency | p. 210–211, 258 |

---

## 9. Implementation checklist for pop!calc

Context assumed about pop!calc (from repo docs read for this study): 49-key pocket scientific calculator with a Focus display (854×480 preview), USB-C, pop-up camera, ESP32-P4 + C6, existing apps **Run-Mat, Graph & Table, History, Catalog, Equation, Matrix, Statistics, Setup, Key Test, System, Variables, Camera/Photos**, bounded exact/symbolic engine (rationals, √, π/e, degree≤8 polynomials, diff, integrate), SHIFT+ALPHA "Tools", `EXACT` toggle, exam lock (SET **Start exam lock**, D50 indicator, restricted mode), key diagnostics, session persistence. The checklist below uses CG100 as the **familiarity reference** (what a student coming from a Casio expects) and separates what to adopt, what to adapt, and what not to copy.

### P0 — Adopt first (high familiarity leverage, low risk)

| # | CG100 pattern | pop!calc action | CG100 basis |
|---|---|---|---|
| P0-1 | **Top-level vocabulary:** HOME grid, SETTINGS (current-app), CATALOG (functions/commands), TOOLS (context ops), VARIABLE, FORMAT | Keep/rename pop!calc's existing keys/menus into one consistent six-verb vocabulary across every app; show the same menu title and order in each app | p. 11–12 |
| P0-2 | **Numbered option numbers on every popup/dialog**, blind quick-select, dimmed when numeric input is required | Add a right-aligned option-number column to every list/dialog; accept digit keys as shortcuts; honour a `Show Option Numbers` toggle | p. 12–14, 272 |
| P0-3 | **Status-bar help text for highlighted items** + battery icon + mode/status chips | Ensure status bar shows: battery, angle/format/exactness flags, alpha/shift pending, contextual hint for highlighted row, busy spinner | p. 7, 9 |
| P0-4 | **FORMAT toggle semantics** (single press toggles exact↔decimal; SHIFT+FORMAT opens format menu; setting can swap) | Keep `EXACT` as the one-press toggle; add a Format popup (standard/decimal, mixed/improper, DMS, ENG) reachable with SHIFT+EXACT and a `FORMAT Key` setting | p. 17–18, 272 |
| P0-5 | **History reuse:** EXE copies highlighted result; editing earlier line recalculates later lines; delete line/all; 30-entry cap visible | Extend pop!calc History/Run-Mat: EXE on result copies expression/result; editing a history line re-evaluates downstream; show cap clearly | p. 16–17 |
| P0-6 | **Tabbed app chrome** (active tab white, inactive black, chevrons at ends) with `TAB ◀/▶` and `▶` = execute-next-step | Use tabs for multi-stage apps (Distribution, Equation, Statistics, Financial, E-CON-like, Python) with the "advance = run" convention | p. 9–10, 31, 55 |
| P0-7 | **One-way vs cyclical tab semantics** and `PAGE DOWN` hides tabs on graph, `PAGE UP` restores; hidden-tab indicator in status bar | Implement for Graph&Table/Run-Mat graph views | p. 9–10, 82 |
| P0-8 | **First-run wizard** (Language → [Country] → Brightness → power/backlight → Battery type) with TAB▶ progression, re-run after reset/RESTART | Mirror the five-screen flow; keep Battery type meaningful for pop!calc's gauge; show HOME when done | HW p. 8–9; p. 251 |
| P0-9 | **Get Started screen** (QR + 8-char device/calculator ID + brightness adjust) on HOME via SETTINGS | Add "About / Get Started" panel with QR to pop!calc docs, device ID, firmware version, brightness slider | p. 8 |
| P0-10 | **Screen capture** (SHIFT+capture, Capt01–20 counter, Capt folder, png/bmp choice, failure feedback) | Keep/align screenshot chord; show "CaptNN" toast; save to capture folder; block in exam/restricted mode; allow graph background image | p. 14, 254, 271 |
| P0-11 | **Exam-lock visual language**: coloured boundary/indicator per mode, timer-reset rules, auto-exit, explicit entry warning + backup/restore of user data, forced power-off 60 min, username blanking | pop!calc already has exam lock + D50; add on-screen boundary/indicator colour + flag glyph + elapsed-time view + help page listing restricted apps; document retained/restored settings like CG100's list | p. 255–258 |
| P0-12 | **Copy/cut/paste chord grammar** and shared clipboard across apps | Keep SHIFT+mark, OK → Copy/Cut menu, paste chord; status-bar selection indicator | p. 11 |

### P1 — High value, schedule next

| # | CG100 pattern | pop!calc action | CG100 basis |
|---|---|---|---|
| P1-1 | **TOOLS pill `…` on highlighted line** signalling extra operations exist | Show a `…` affordance on rows with context tools and make SHIFT+ALPHA/TOOLS contextual menu mirror it | p. 12 |
| P1-2 | **CATALOG structure:** categories → All A–Z jump → History (10, pinnable) + Variable Data + syntax display (line syntax in All/History) | Upgrade pop!calc Catalog: add grouping tabs/categories, A–Z jump via ALPHA, History with pin, syntax panel/help line, app-variable group | p. 12, 273–274 |
| P1-3 | **VARIABLE menu groupings** with inline content previews: Alpha, Function, Vector, Matrix, List | Extend pop!calc Variables manager with groups + one-line value previews; include list/matrix/vector when present | p. 12, 19–29 |
| P1-4 | **Per-app SETTINGS + global settings split**, with ◆ default markers and On/Off switches | Split pop!calc Setup into Global vs App tabs; add settings for graph (Grid, Axes, Label, Coord, Derivative, Table with Graph, Show V-Win Settings, Background, Ineq fill, Draw Type), Statistics (Q1Q3 type, Sub Name, List file), etc. | p. 266–272 |
| P1-5 | **Natural input helpers:** `INS` wraps previous value as function argument; overwrite toggle in linear mode; `×10ˣ` key modes with auto-parentheses; `SHIFT+EXE` decimal | Add insertion/argument wrap in editor, ×10ˣ mode setting, decimal-now shortcut | p. 10–11, 21, 300 |
| P1-6 | **Distribution app** (Select → Setup → Results; 8 distributions; Variable/List data; editable x/p inverse; save to list) | Build as an early addition to Equation/Statistics suite; reuses one-way tab pattern | p. 55–58 |
| P1-7 | **Statistics depth:** list files (6×26), sub-names, colours, multi-list sort, 12 regressions, 1-var graph suite (box, histogram, broken line, pie, bar, NPP, NDC), Graph1–3 setups, tests (Z/t/χ²/F/ANOVA), intervals | Pop!calc already has 1-var stats; extend toward regression models + Graph setups + tests as tab flows | p. 31–54 |
| P1-8 | **Equation app as tabs:** Simultaneous (2–6) / Polynomial (2–6, Δ for quadratics) / Solver (Newton with Lft/Rgt + convergence warning) along pop!calc's exact solver | Wrap pop!calc's quadratic/polynomial/exact solver in CG100-style Type → Degree/Unknowns → Editor → Result flow; add discriminant row | p. 119–121 |
| P1-9 | **Num Ineq-style inequality results** ("No Solution"/"All Real Values") | Pop!calc's exact engine + inequality rendering could expose interval output | p. 122 |
| P1-10 | **Financial tabbed solver** (9 modes; Solve-for row; merged results; v2.20 arrow-switching + tools popup) | Lower priority for a scientific-first device, but the "merged Setup+Result, ◀▶ select unknown" pattern is cheap to reuse elsewhere | p. 148–158; [TP-2.20] |
| P1-11 | **Graph & Table templates:** built-in families + linear equation templates `ax+by+c=0`, `y−y1=m(x−x1)`; inequalities with Union/Intersection fill; Table-with-Graph split + Graph-Link; Trace/Graph-Solve/Modify/Sketch tool set | Add linear templates and domain-restricted/list-parameter graphs; adopt split table+graph and graph-link; add Modify and Sketch if budget allows | p. 78–91 |
| P1-12 | **Base-N four-base result view** and logic ops | Cheap, well-liked addition; pop!calc has hex/binary ambitions? If so, show Hex/Dec/Oct/Bin simultaneously | p. 145–147 |
| P1-13 | **Onboarding affordances:** Input Descriptions, Key Help overlay (`0` in Geometry), wizard lines + ✔ confirmations, confirm dialogs for destructive ops | Add context "?" help via TOOLS/HELP; first-line setup hints; destructive confirmations | p. 56, 187 |
| P1-14 | **Memory & transfer hygiene:** backup/restore single bundle, per-item g4m-style containers, CSV import/export with delimiter options and sub-name row, 8.3-safe naming or better | Provide CSV export/import for Statistics/Spreadsheet; single-file backup/restore; document formats | p. 246–250, 296–299 |
| P1-15 | **Screen Receiver-like mirroring** (USB screen streaming) + USB Flash drive mode | pop!calc has USB-C; a "display mirror / capture to host" mode is a high-delight feature | [TP-2.10]; p. 262–265 |

### P2 — Later / nice-to-have differentiators

- **Python/MicroPython sandbox** with editor, shell, autocomplete, indentation, and plot/turtle/pixel modules (p. 123–144). If pop!calc adds a scripting app, copy the CG100's module list (`math`, `random`, plot lib, turtle, casioplot with `getkey()`), 300-line/255-char limits, and the auto-lowercase alpha-lock editor ergonomics.
- **Spreadsheet app** (999×26, ~30 KB cap) with Fill/Sequence, relative/absolute refs, Grab, `Cell*()` functions, in-sheet stats/graphs; **fix CG100's flaws**: allow OK to edit cell, add visible formulas/values toggle, keep within memory budget. (p. 59–76)
- **E-CON-style sensor dashboard** would map neatly onto pop!calc's camera/peripheral hardware only if a sensor story emerges; the Preparation/Analysis tab split, setup memory, and Analysis tools (Trace/Average/Slope/Area/Fit) are a reusable template for any live-data app. (p. 200–245)
- **3D Graph** (templates + z=f(x,y) + solids of revolution + cross-sections/relationships) — high effort, low exam value; skip unless strategic.
- **Dynamic Geometry** with measurement box, construct/transform, animation tables — strong STEM differentiator but large; could be scoped to a "Geometry lite".
- **Prob Sim** (6 sims with bias weights, seeded RNG, table/graph results, store to lists) — cheap and fun; good demo material.
- **Database** (periodic table with IUPAC data + CODATA constants, My Drawer favourites, store-to-variable, CSV/spreadsheet export) — moderate; also note it is disabled in every exam mode, so treat as non-exam extra.
- **Dyna Graph / Conic / Recursion / Num Ineq** — specialist; Conic's Graph Solve table is a neat reference if pop!calc extends its graph engine.

### Explicitly DO NOT copy (or "copy carefully")

| CG100 trait | Why not / what to do instead |
|---|---|
| Popup-menu-everywhere for unit conversions | Give pop!calc a two-slot unit converter (`value unit → unit`) or an inline picker; do not require re-opening CATALOG for the second unit |
| Only two tab labels visible | Render a scrollable/compressed full tab strip (pop!calc's 854×480 landscape display has room) with active highlight and overflow indicators |
| Spreadsheet edit via TOOLS only | OK/F2-style direct edit; TOOLS still offers Edit Cell |
| No direct value reuse from history | pop!calc already improves (EXE recall); keep one-press reuse |
| 8-character filenames/folders/names | Support longer names (32–64 chars), case-insensitive, with 8-char compatibility aliases only if importing Casio files |
| ~61 KB main memory / ~4.5 MB storage | pop!calc has room for more; use sane quotas and show usage |
| 12-hour exam auto-exit relying on clock | pop!calc's hardware lock is stronger; keep optional timer exit but never as the only control; keep tamper-evident indicators (D50) and recovery policy |
| Removing user freedom (no Basic, no add-ins, locked BFile API, jailbreak cat-and-mouse) | If pop!calc exposes scripting/plugins, design a sanctioned, signed or sandboxed extension path with a persistence API; don't ship a walled garden that invites jailbreaks |
| Python unable to read calculator variables | Let scripting read/write pop!calc lists/matrices/variables through a documented bridge |
| "Connected → Time-based fixed" ambiguity/documentation bugs | Keep manual/spec strings generated from a single source of truth |
| 2×AAA/AAA battery type prompt after every battery change | Keep battery chemistry optional/auto-detected if hardware permits |
| Loss of physical 3-pin transfer while advertising "3-pin connector" | Ensure every physical port in pop!calc has a documented user-facing function (USB-C: charging/data/flash/mirror; expansion: sensors/accessories) |
| Truncated long strings / 3-line popup boxes | Use dynamic-width dialogs with wrapping/scrolling; localise with length budgets (the 2.10 fixes were all truncation bugs) |
| Deep hidden chord for diagnostics | Keep pop!calc's existing diagnostics discoverable via an explicit menu, plus a documented recovery key chord |

### Suggested pop!calc adoption sequence (incremental)

1. **Chrome pass:** option numbers everywhere, status-bar hints + chips, §3.2/§3.4; FORMAT toggle/menu; History reuse; clipboard grammar. (No new maths.)
2. **Wizard + Get Started + Capture:** first-run wizard, About/Get Started screen, capture toast + folder + format setting, busy spinner + AC cancel.
3. **Settings/Catalog/Variable pass:** split Global vs App settings with ◆ defaults, grouped CATALOG with A–Z jump + pinned History, grouped VARIABLE with previews, TOOLS `…` affordance.
4. **Tab architecture:** apply one-way/cyclical tabs to Statistics, Equation (new Type/Editor/Result shells around existing solver), Graph&Table (Function/Graph/Table + split view + Graph-Link), Distribution (new), Financial (optional).
5. **Exam Mode parity:** boundary colour/flag per mode help page, elapsed time, "restricted apps" viewer, preserved-settings list, forced power settings, entry/exit dialogs modelled on §4.21 while retaining pop!calc's verified D50 lock.
6. **Extras:** Base-N, Prob Sim, Database, Spreadsheet-with-fixes, scripting sandbox, sensor dashboard, Geometry/Dyna/Conic/3D as roadmap allows.

---

## 10. Sources and confidence notes

### 10.1 Primary

- **S1** — Casio, *fx-CG100 (Version 2.20) / fx-1AU GRAPH (Version 2.20) Software User's Guide*, EN, SA2608-C, published 8/2026, 310 pp. File: `C:\Users\michael\AppData\Local\Temp\opencode\cg100-research\fx-CG100_Soft_v220_EN.pdf`. Cited as `(p. N)`.
- **S2** — Casio, *fx-CG100 / fx-1AU GRAPH Hardware User's Guide*, EN, SA2608-B, 8/2026, 17 pp. Downloaded from `https://www.casio.com/content/dam/casio/global/support/manuals/calculators/pdf/2022/mutual/fx-CG100_1AUGRAPH_Hard_EN.pdf`. Cited as `(HW p. N)`.
- **S3** — Casio online manual v2.20 index: `https://support.casio.com/global/en/calc/manual/fx-CG100_1AUGRAPHv220_en/` (HOME screen icon order; site map).

### 10.2 Web / secondary (accessed 2026-12-14)

- **[TP-2.20]** — critor, "Mise à jour 2.20 pour Graph Math+, fx-CG100 et fx-1AU Graph", TI-Planet, 31 Aug 2026: `https://tiplanet.org/forum/viewtopic.php?f=51&t=27477` (version numbering, dates, CY875/876/877, Dutch language, Finance redesign and new unknowns, self-diagnostic chord, update package links).
- **[TP-2.10]** — critor, "Mise à jour 2.10 pour Graph Math+, fx-CG100 et fx-1AU Graph", TI-Planet, 17 Dec 2025: `https://tiplanet.org/forum/viewtopic.php?f=51&t=27228` (Screen Receiver, version numbering and build dates, E-CON5/CLAB, exam mode table and colours, linear templates, translation fixes, popup truncation fixes, CATALOG P/C, ×10ˣ auto-parentheses, removed apps/languages).
- **[OS-UK]** — Casio Education UK, "fx-CG100 OS updates": `https://education.casio.co.uk/support/os-files/os-files-os-files-cg100-os/` (2.10 key updates list, pre-update notes, step-by-step update guide, OS ERROR recovery, 10–15 min update).
- **[EDU]** — Casio Education US, fx-CG100 product page: `https://www.casioeducation.com/graphing-calculators/fx-cg100` (ClassWiz CG positioning, no CAS, dedicated keys, screen capture .g3p/.bmp wording, SAT/PSAT/ACT/AP approval, MicroPython) and `[CASIO-EDU-US]` bullets (3-pin data connector, USB-C, 4×AAA).
- **[CASIO-INTL]** — Casio international product page: `https://www.casio.com/intl/scientific-calculators/product.FX-CG100/` (specs: 216×384 dots, 21×8 chars, 15 internal digits, 26 nested parentheses, 28 variables, 170 h, 187.5×88×18.6 mm, 225 g, hard case).
- **[CASIO-CATALOG]** — Casio 2026 General Catalog PDF (`https://www.casio.com/content/dam/casio/global/calculator/catalog/general-calculators-catalog.pdf`): 61,000 bytes user memory, 4.5 MB storage, feature list, compatible graphing models (fx-CG100, GRAPH MATH+, fx-1AU GRAPH).
- **[EGADGET]** — e-Gadget, "Casio fx-CG100 の概要" (updated 16 Dec 2025): `https://egadget.blog.fc2.com/blog-entry-2507.html` (comparison table fx-CG100 / Graph Math+ / fx-CG50: display 216×384 16-bit, Python drawing 192×384, main ~61 KB, storage ~4.7 MB (~4.5 MiB), no Prizm SDK add-ins, no Casio Basic, extra Python modules).
- **[EDDIE]** — Eddie's Math and Calculator Blog, "Casio fx-CG 100 in Pictures and First Impressions", 30 Apr 2025: `http://edspi31415.blogspot.com/2025/04/casio-fx-cg-100-in-pictures-and-first.html` (61,440 bytes main memory; 4,793,072 bytes storage; US $119.99).
- **[YT-CALC-CULTURE]** — Calculator Culture, "Casio fx-CG100 ClassWiz Calculator Review", YouTube `uhIl-BgD1_s` (transcript retrieved via search): hardware impressions, key feel, no F-keys, FORMAT key convenience, history reuse via EXE, unit conversion friction, MicroPython/turtle, removal of SDK/add-ins.
- **[PLAT]** — cheparukhin/cgdoom-cg100, `docs/PLATFORM.md` (`https://github.com/cheparukhin/cgdoom-cg100/blob/main/docs/PLATFORM.md`): verified hardware/OS/keymap matrix, LCD controllers, OS versions/call addresses, MPM add-in loader, storage size, display timing — community technical reference (treat add-in/MPM items as unofficial).
- **[FORUM]** — hpmuseum.org forum threads "Casio fx-CG 100 Now on Sale" (`thread-23465`), "Casio fx-CG100 bugs & fixes" (`thread-23716`), "Verdict between Casio CG-100 or CG-50" (`thread-23228`), "Casio's CG-100 vs 9750G III" (`thread-23800`): hands-on likes/dislikes (Base-N, Distribution, PAGE keys, DMS entry; unit conversion, Spreadsheet, Python isolation, storage, 3-pin port only for exam unlock).
- **Quick Start Guide** — Shriro Australia, *fx-1AU GRAPH Quick Start Guide* (OS 02.00.1202), references to PAGE UP/DOWN "flow keys", FORMAT key behaviour, Catalog paging (snippets via search).
- **Wikipedia** — "Casio graphic calculators" (ClassWiz CG series announced at NCTM late Sept 2024; France Graph Math+ March 2024; USB-C and 2.5 mm I/O).

### 10.3 Confidence summary

| Area | Confidence | Notes |
|---|---|---|
| Manual-cited features, pages, settings, formats | **High** | Extracted directly from pymupdf text of v2.20 PDF; a handful of icon-only items (distribution of screenshots, key glyphs) are described from surrounding text |
| OS dates, version suffix scheme, 2.10/2.20 changes | **High** for dates/version fields; **Medium** for ones-digit meaning | From TI-Planet articles and Casio UK page; ones-digit purpose not documented |
| Exam-mode per-feature restriction matrix | **Medium** | From TI-Planet 2.10 article (fx-CG100 not tested by them); manual directs users to in-app Exam Mode Help rather than tabulating |
| Language list (6) | **Medium-High** | Dutch addition from TI-Planet 2.20; prior 5 inferred from 2.00 pop-up languages |
| Country-specific HOME/Catalog differences | **Low–Medium** | Manual states the effect, not the exact layouts; screenshot-only in sources |
| Hardware internals (CPU, flash, LCD controllers, keyboard matrix) | **Medium-High** | Community-verified [PLAT] (not Casio-published); consistent with Casio specs |
| E-CON5 custom-sensor conversion function list, Conic template list | **Medium** | Headings/partial text extracted; complete lists appear only in screenshots |
| Third-party jailbreak/MPM statements | **Low (unofficial)** | Included only as background; not relevant to stock UX |

*End of document.*
