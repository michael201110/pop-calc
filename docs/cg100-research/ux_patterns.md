# Casio fx-CG100 (ClassWiz CG) UI/UX Patterns — Research Report for pop!calc

**Scope:** fx-CG100 OS 2.00/2.10/2.20 (siblings Graph Math+, fx-1AU GRAPH).
**Primary source:** *fx-CG100 / fx-1AU GRAPH Software User's Guide v2.20 EN* (310 pp.; PDF page numbers = printed page numbers). PNGs extracted from the manual: 444 unique 384×216 captures (386×218 images include a 1 px border around the real 384×216 screen). Reddit's JSON API returned HTTP 403, so Reddit evidence is from indexed search snippets.

**Source keys:** **[M p.N]** = v2.20 manual PDF page N; **[Shot p.N]** = screenshot embedded on that page; **[CC]** = Calculator Culture YouTube review `uhIl-BgD1_s`; **[TP2.00/2.10/2.20]** = TI-Planet `t=26914/27228/27477`; **[EG2507/2497/2510]** = e-Gadget blog 2507/2497/2510; **[HP16/HP65]** = HPMuseum threads 23716 (post #6) / 23465 (posts #73, #75); **[CJ]** = Casio Japan developer interview `K-143`; **[UK]/[US]** = Casio Education UK/US pages; **[ED]** = Eddie's blog first impressions. URLs at end.

> **Canvas note:** pop!calc currently renders an **854×480** logical landscape canvas (`firmware/components/ui/ui.cpp:1042`), not 384×216. CG100's 384×216 chrome scales ≈2.22× (23 px status bar → ≈51 px, 22–23 px tab bar → ≈49 px). Exact CG100 pixels are given; pop!calc pixel sizes are in brackets.

---

## Executive summary

The CG100 feel comes from five things: (1) a monochrome "workbench" around a colorful content area — 23 px black status bar, 23 px black tab bar only on tabbed apps, white app window, one blue title color; (2) **bottom tabs instead of F1–F6**, one button per view; (3) a **status bar that doubles as a key-hint line** (`[TOOLS][OK]: Edit/View Value`); (4) **option-numbered menus and white rounded popups over a checkerboard scrim**, so users never lose context; (5) **one highlight grammar** — full-row black selection, right-aligned value + `›`, pill switch, large underlined number inputs. On top of that sit round convex 3-color keys (white primary, green SHIFT, orange ALPHA, Z-pattern layout) and named single-purpose keys (HOME, SETTINGS, CATALOG, TOOLS `…`, VARIABLE, BACK, TAB ◀/▶, PAGE UP/DOWN). History reuse (highlight + EXE) and one-press FORMAT toggle are the most-praised workflow fixes. The main friction points are depth and hidden affordances: three-trip Catalog unit conversion, only two visible tab names, Spreadsheet editing buried in TOOLS, no name search in Python's file picker, and a two-stage PAGE UP/DOWN.

---

## 1. Visual and layout system

### 1.1 Canvas and chrome
* **Display:** 384×216 px, 16-bit color (65,536 colors), backlit [EG2507].
* **Measured from captures [Shot p.9, p.12, p.13, p.17, p.56, p.82]:** status bar **23 px** (10.6 % of height, black, white text) [≈50 px]; tab bar **22–23 px** (10.2 %, black) [≈48 px]; app window **193 px** without tabs, **170 px** with tabs. Hiding tabs on a graph recovers +23 px (~12 % more plot height) [M p.82]. Margins ~4–12 px, row pitch 18–24 px. No gradients, shadows, or decorative borders; flat 1-bit look except icons/graphs. Reviewer: tab bar is "a waste of about 1/8 of the screen" [HP16].

### 1.2 Status bar
| Context | Content |
|---|---|
| HOME | Battery outline icon at left; centred `HOME` (no brand wordmark) [Shot p.9] |
| Normal app | Battery, input/status glyph (`√π`, alpha-lock `aα`/`aa`), angle + number format `Rad Norm1`, small status icon, complex mode `Real` [Shot p.9, p.13, p.17, p.123] |
| Transient modes | Key hints replace the mode cluster: `[TOOLS][OK]: Edit/View Value`, `[OK]: Paste`, `[←][→]: Select Figure`, `[TOOLS]: Choose Fit Function`, `[OK]: Change Setup` [M p.62–63, p.181, p.226; Shot p.56] |
| Graph with hidden tabs | Page-up glyph at far right = tabs restorable via PAGE UP [M p.9–10, p.82] |
| Busy | Rotating spinner upper-right during calculations; AC interrupts [M p.7] |
| Exam Mode | Flashing icon/flag letter at upper right + full-screen border: IB green, Netherlands yellow, Portugal blue, UK magenta, Texas cyan [M p.256; TP2.00/2.10] |
| Low battery | Low Battery Warning dialog; replace batteries immediately [M p.15] |

Icons are paired with words (`Real`, `Rad Norm1`, `HOME`) except battery and glyph badges.

### 1.3 Title, tabs, list highlight
* **Title:** list/form apps show a bold saturated-blue (`#0000FF`) title at top-left: `Select Distribution`, `Normal`, `Main Memory`, `System Manager`, `Financial`, `Probability Sim` [Shot p.9, p.55, p.195, p.202, p.246, p.251]. Calculate starts directly with the expression [Shot p.9]. Tabbed apps use the tab label as title; some add an in-window blue header (`anX+bnY=cn`, `module.py`) [Shot p.119, p.123].
* **Tab bar [Shot p.9, p.55, p.77, p.119, p.123, p.246]:** black; left gutter `|←`, right gutter `→|` (both always visible in captures); two broad tabs (~142 px each at 384 wide). **Active = white fill, black text, pointed/chevron right edge. Inactive = black fill, white text, diagonal cut.** Two types [M p.9–10]: **one-way wizards** (Distribution `Select→Setup→Results`; Prob Sim `Probability→Setup→Result`; Statistics `List Editor→Setup→Results`; E-CON5 `Preparation→Analysis`) and **cyclical views** (Graph&Table `Function⇄Graph⇄Table`; Python `Editor⇄Shell`; Memory `Main Memory⇄Storage Memory`; Equation `Editor→Result`).
* **Tab verbs:** Python tab keys = Run; Spreadsheet right-tab jumps to Stats Setup (criticized) [M p.123; HP65]. **Hiding:** on a graph, PAGE DOWN/OK/AC hides the bar; PAGE UP restores; not in E-CON5 [M p.10, p.82]. Only two labels are visible even in 3–4-tab apps, hiding features from less curious users; 2.20 cut Finance from 4 to 3 tabs [TP2.20].
* **Selection grammar:** full-width black row, white text; selected option circle inverts. HOME selected tile gets a black rounded rectangle behind the icon only. Spreadsheet/stat cells use black fill with blue row/column headers [Shot p.9, p.13, p.31, p.187].

### 1.4 Color, palette, typography
* **UI palette:** pure white, pure black, blue titles; HOME icons add navy `#082888`, orange `#F05400`, light blue `#006CE8`, red. Graph: white, cyan grid, blue/red curves, black axes [Shot p.77]. "Significantly less use of color in the interface design" [HP16]. **Data palette (7):** Black, Blue, Red, Magenta, Green (default), Cyan, Yellow [M p.270]. Colors also encode graph rows (mini color+line-style+on/off icons), Distribution `Color` swatch, Spreadsheet text cells (thick left bar; constants/formulas right-aligned) [M p.56, p.60, p.81]. **Keyboard:** white/green/orange on black, chosen with quantified color difference [CJ; US]. Exam border colors always paired with a flag/icon glyph [M p.256].
* **Typography:** rounded in-house "pop" pixel sans-serif for menus/titles [CJ; EG2507]; fixed-cell monospaced-feeling columns for settings/forms/tables (label, colon, aligned value) [Shot p.9, p.55, p.208]; Natural Textbook Display 2-D math with right-justified results [Shot p.9; UK]; natural input only on CG100 (linear I/O removed) [ED; HP16]; smaller monospaced Python editor font with blue/red syntax color (Shell 8 lines) [EG2497; Shot p.123]. "Font improvements are nice" [HP16]; CG100 menus are "a lot clearer and easier to use" than CG50 [CC].

### 1.5 HOME
4 columns × 3 rows = **12 icons per page** [Shot p.9]; 20 apps → 2 pages with thin right-edge scrollbar [EG2507]. White circled shortcut badges at icon top-right (`1–9`, then `A–K`); label below; pressing the badge key launches directly [M p.9]. **International page 1:** Calculate(1), Statistics(2), Distribution(3), Spreadsheet(4), Graph&Table(5), Dyna Graph(6), Conic Graphs(7), 3D Graph(8), Recursion(9), Equation(A), Num Ineq(B), Python(C); page 2: Base-N, Financial, Geometry, Prob Sim, Database, Memory, Exam Mode, System. UK top row: Calculate, Equation, Distribution, Statistics, then Graph & Table and Num Ineq; J=System, K=Exam Mode [UK; TP2.00]. Country changes order, Catalog categories/order, and Exam Modes [M p.252].

### 1.6 Dialogs, option numbers, inputs
* **Popup frame:** white rounded rectangle, bold centred title (`Settings`, `Reset OK? / Settings`, `Number of Trials`) over a 50 % checkerboard scrim that leaves the work screen visible ("you don't lose where you are") [Shot p.12, p.13, p.195; CJ]. Popups scroll internally (Settings rows 1–5, then 6–9) [Shot p.13].
* **Option numbers:** faint circled digit/letter at row start; **On by default**; toggle `Show Option Numbers` in Settings; number/letter keys work even when numbers are hidden; numbers are **dimmed** when the highlighted field expects numeric entry. A–L can be pressed without ALPHA for option letters, M–Z need ALPHA [M p.12–14, p.272].
* **Row controls [M p.11, p.266; Shot p.12–13]:** submenu = value + `›`; toggle = pill switch (`√π Result`, `Show Option Numbers`); radio/choice list = checkmark `✓` or black highlight (`Select Type:`); action row immediate. Confirm dialogs: `1 OK` / `2 Cancel` [Shot p.13]. Input dialogs: range hint `[1~999]:`, large right-aligned underlined value with cursor; `File Name:` dialog with large bottom-right underlined name [Shot p.195, p.208]; table-domain dialog rows `Start/End/Step` [M p.90].
* **Color picker:** `Color` row shows solid swatch; OK opens palette [M p.56, p.81]. **Error styling:** modal popup with bold `Syntax ERROR`/`Math ERROR`/`Can't Solve! …` + short explanation; OK/BACK returns to input; table pp. 300–306 [M p.7, p.300–306]. 2.00 localized popups were fixed-height and clipped in FR/IT/PT/ES; 2.10 shortened strings instead of resizing [TP2.10]. **Soft keyboard:** Python `Character Select` (TOOLS) shows a symbol strip above the tab bar with orange up/down page triangles; no on-screen QWERTY [Shot p.125].

---

## 2. Navigation and interaction grammar

* **HOME** (house icon; renamed from MENU): unconditional return to the top screen [CJ].
* **SETTINGS:** inside an app, opens that app's Settings popup (app-specific items first, common "General" items later) [M p.11, p.266]. **On HOME it opens "Get Started"** (QR, 8-char Calculator ID, ◀/▶ brightness, BACK returns) [M p.8; TP2.00].
* **CATALOG:** categorized functions/commands/symbols + `[All]` alphabetical + `[History (Pin)]` + `[Variable Data]`; app-specific in Python/Base-N [M p.12, p.273]. **TOOLS (`…`):** app/tab/highlight-contextual operations; a highlighted row with `…` advertises extra TOOLS actions (line color, delete, matrix row ops) [M p.12, p.81, p.209]. **VARIABLE:** variables/functions/vectors/matrices/lists **with current contents shown inline** [M p.12].
* **BACK (`b`):** cancel/return one level; closes popups; Geometry `b` twice hides measurement box. **AC (`a`):** clear entry / interrupt computation. **OK (`O`) = EXE (`E`):** OK confirms menu choices, EXE executes calculations bottom-right, but they are interchangeable [M p.7; UK FAQ; TP2.00].
* **TAB ◀/▶:** previous/next tab. **PAGE UP/DOWN:** first press moves highlight to top/bottom of current page; second press actually changes page [HP16].
* **FORMAT:** default toggles exact (fraction/π/√) ↔ decimal; SHIFT+FORMAT opens Format menu (Standard/Decimal, mixed/improper, sexagesimal, ENG/Reverse ENG). Setting `FORMAT Key` swaps Toggle ↔ Menu [M p.17–18, p.272]; in Base-N FORMAT cycles input base [ED; CC].
* **SHIFT/ALPHA:** one-shot; lock via SHIFT+ALPHA-key, shown in status bar. SHIFT+×10ˣ screen capture (Capt01–20); SHIFT+0 / SHIFT+. start copy range / paste, OK opens Copy/Cut [M p.11, p.14]. Holding cursor keys auto-repeats/high-speeds pointer [M p.159]; no global long-press modifiers.
* **Shortcuts/focus:** single highlight; arrows move; OK/EXE activate; number/letter option keys work from anywhere in the current menu/dialog even if hidden [M p.13]. HOME accepts direct 1–9/A–K launch [M p.9]. `C > All` jumps by first letter; Python autocomplete (↑/↓ scroll, ▶/OK accept, ◀ cancel; cannot disable) [M p.125–126, p.273]. `C > History (Pin)`: TOOLS pins/unpins; pinned first; 10 recent kept [M p.273; UK].
* **In-place cycling (2.20 Finance):** ◀/▶ on a highlighted selector row moves to previous/next problem type/unknown with on-screen arrows; the old popup remains under TOOLS [TP2.20].
* **Global vs app settings:** per-app Settings popup includes General items (Angle, Complex Mode, Display, Fraction/√π Result, Simplify, ×10ˣ Key, Show Option Numbers, FORMAT Key, Grid/Axes, Q1Q3 Type…). System app holds Language, Country, Display Settings, Power Properties, Battery, CSV, Capture Format, User Name, Version/OS Update, Reset [M p.266–272, p.251–254].
* **Persistence:** RESTART keeps stored data, loses unfinalized edits [M p.15]. Exam Mode backs up Main Memory/settings, discards exam-time data, forces 60-min auto-off/blank username/(NL) √π off [M p.255–258]. Python always opens `module.py`; Shell heap resets on return from Editor (`* SHELL Initialized *`) [M p.124, p.127; EG2497].

---

## 3. Keypad design and labels

* **Inheritance:** ClassWiz CW scientific layout; marketed as seamless transition from fx-991CW/83/85GT CW; teachers confirm students already know HOME/Catalog/nav menus [UK; CJ].
* **Design [CJ; US; CC; ED; TP2.00]:** round **convex** keys (raised centre) replacing rectangles — fewer mis-presses claimed, "polarizing", can rotate slightly; single-purpose top band HOME, SETTINGS, CATALOG, TOOLS `…`, VARIABLE, BACK (no SHIFT/ALPHA legends); centered cross d-pad with OK; TAB ◀/▶ and PAGE UP/DOWN flanking it (8 nav keys); EXE bottom-right with FORMAT next to it; **no F1–F6 / soft-key labels**; white primary / green SHIFT / orange ALPHA with glyphic icons; **Z-pattern** reading path function keys top-left → numbers → EXE bottom-right.
* **Praise:** key feel "among the best", contrast/readability, option-number shortcuts, direct PAGE keys, DMS on SHIFT+`+`, Base-N showing all four bases, history reuse, FORMAT toggle, Catalog pinning [HP16; HP65; CC; ED].
* **Complaints:** deeper menus/more keypresses ("most operations take more keypresses"); round keys polarizing/rotating; missing comma/?/{}; duplicate "Sci Notation" mode names; FORMAT menu relegated to SHIFT by default (CG100 reversed Graph Math+ default); no Casio Basic/SDK; 3-pin port only unlocks Exam Mode [HP16; HP65; TP2.00; TP2.10; EG2507].

---

## 4. App-specific UX conventions

* **Calculate:** tabs `Calculation | Vector`. Cursor far-left; EXE → right-justified result next line [M p.16]. **History (30 sets):** ↑/↓ highlight; ◀/▶ edits; EXE recalculates the line and dependents; OK on a result copies it (reviewer flow: highlight value → EXE copies into current calculation); vector/matrix/list results open Ans window [M p.17; CC; Shot p.17]. TOOLS ▸ Delete Line/Delete All. Leading operator auto-inserts `Ans`; changing `√π Result` clears history [M p.16–17]. **Unit conversion friction:** three Catalog trips — Catalog ▸ Unit Conversions ▸ category ▸ from-unit, Catalog ▸ Unit Conversions ▸ `▸`, Catalog ▸ Unit Conversions ▸ category ▸ to-unit; syntax `25.4 [cm]▸[in]`, 18 length units + area/volume/time/temperature… [M p.30, p.291]. "Absolutely awful, maybe the worst I've seen" [HP16]; "a lot more friction … pros and cons of pop-up vs soft menus" [CC].
* **Graph & Table:** cyclical `Function→Graph→Table`. Function rows show color/line-style/on-off icons; types y=, r=, Param, X=, inequalities via Setup/Type menu [M p.77–81]. Drawing opens the **View Window dialog** (`Show V-Win Settings` On by default); out-of-range dialog offers `View Window / Auto Zoom / Cancel` [M p.77, p.82, p.267]. Tabs hide on Graph; PAGE UP restores. Graph tools: pan arrows, ± zoom; TOOLS ▸ View Window (pre-sets Initialize/Trigonometric/Standard/Square), Zoom (Auto/Box/In/Out/Square/Integer/Round/Original/Previous), Pan hand, Trace, Sketch, Fade I/O, Modify [M p.82–85]. Table: editable x-column; TOOLS ▸ Set Table Domain ▸ Range (`Start/End/Step`) or List; Row Add/Insert/Delete; Store List; `Table with Graph` split view with Switch Active Window [M p.89–91].
* **Statistics:** ▶ on List Editor opens `Select Type:` popup with ✓ options (Summary Statistics, Draw Statistics Graph, Hypothesis Test, Confidence Interval) → populates Setup → ▶ Results [M p.31–38; Shot p.31]. List Editor columns List 1–4, SUB row, numbered rows, black active cell [Shot p.31–33].
* **Spreadsheet:** blue column/row headers, thick-frame active cell, edit box; text left-aligned with left bar, numbers right-aligned [M p.59–60; Shot p.187]. **Friction:** editing requires TOOLS ▸ Edit ▸ Cell; OK, EXE and right-tab all jump to Stats Setup — "OK should edit the cell" [HP16; HP65]. CSV exports numeric cells only [HP65].
* **Distribution:** one-way `Select→Setup→Results`. Select list with curve thumbnails; Setup has blue distribution title, colon-aligned form, `Tail` row with mini curve sketch + `›`, `Data` radio, `Color` swatch, TOOLS ▸ Input Descriptions; Results has editable x/p inside the probability formula, shaded graph, status hint `[TOOLS][OK]: Edit/View Value`; editing p does inverse (normal only) [M p.55–57; Shot p.55–57].
* **Equation / Matrix:** `Editor | Result` tabs; blue header `anX+bnY=cn`; bracket-style rows; Result lists solved variables [Shot p.119; M p.119]. Matrices use TOOLS ▸ Edit/Row/Column/Dimension, `m×n` dialog [M p.22–28].
* **Financial (2.20):** 3 tabs `Financial | Setup | Graph`; problem-type header is an in-place blue selector with ◀▶ arrows; `Solve for` row cycles with ◀▶; TOOLS keeps popup lists [TP2.20]. **Base-N:** all four bases shown simultaneously; FORMAT cycles input base [HP16; CC].
* **Geometry:** bottom measurement box shows a huge yellow/blue value on black with lock icon and up-arrow icon palette (Coordinates, Distance, Slope, Angle, Area…); V toggles, `b` twice hides; **Key Help** via `0` or TOOLS ▸ Key Help [M p.174–187; Shot p.174].
* **Database:** periodic table cursor + info line; TOOLS ▸ Search (name/atomic no./weight); constants copyable to alpha variables [M p.188–194].
* **Prob Sim:** `Probability | Setup | Result`; Result re-runs on OK; TOOLS ▸ Results Display (Table/Graph/Graph+Table), Store, Delete [M p.195–199].
* **E-CON5:** `Preparation | Analysis`; channel rows explained in status bar; Setup popup with option numbers 1–5; Measurement Method form; coloured file-type icons; `File Name:`/`acce…` inline save dialog [M p.202–209, p.222–224; Shot p.202, p.208].
* **Memory / System / Exam:** Memory `Main Memory | Storage Memory`, blue titles, colon-aligned byte sizes, file/group icons. System Manager list (Reset, Version, Language, Country, Display Settings, Power Properties, Battery Settings) with icon+chevron rows [Shot p.246, p.251]. Exam Mode: HOME ▸ Exam Mode (K) ▸ Enter Exam Mode ▸ mode list (IB, Netherlands, Portugal, UK, Texas) ▸ `Enter Exam Mode?` ▸ 3 s "Entering Exam Mode…" ▸ colored border + flashing flag; restricted apps greyed on HOME; Elapsed Time/Re-Enter; exit via USB, 12 h, or another calculator [M p.255–258; UK].

---

## 5. Onboarding and first use

* **First power-on / after `Initialize All` / RESTART** runs a mandatory sequence [M p.15, p.251–253]: **Language** (6 languages; Dutch added 2.20 [TP2.20]) → **Country** (International/Portugal/UK/US; affects HOME order, Catalog, Exam Modes) → **Display Settings** brightness (◀/▶) → **Power Properties** (Auto Power Off 10/60 min; Backlight 30 s/1/3 min) → **Battery Settings** (Alkaline/Ni-MH, warning, OK/Cancel). RESTART reruns this without clearing stored memory.
* **Get Started:** HOME+SETTINGS shows QR (`wes.casio.com/calc/cg/`, encodes software ref `CY-876` and device ID) + 8-character Calculator ID; ◀/▶ brightness shared with Display Settings; BACK returns [M p.8; TP2.00].
* **Defaults:** Radian, Norm1, Complex Real, improper fraction, `√π Result` On, `FORMAT Key` Toggle, `Show Option Numbers` On, `×10ˣ` = `×10□` Sci Notation with auto-parentheses (2.10), Q1Q3 Standard, Sub Name On, View Window dialog On [M p.267–272; TP2.10; EG2507].
* **Help surfaces:** status-bar hints, Distribution `Input Descriptions`, Geometry `Key Help`, `Exam Mode Help`, full-word menu labels ("minimal abbreviations" [UK]). No interactive tutorial/coach marks; discoverability relies on option numbers, hints, preset sample expressions, QR/manual.
* **Pitfalls:** (1) unit conversions three Catalog deep; (2) no top-level popular "Symbols" category on CG100 (Graph Math+ has it) [TP2.00; EG2507]; (3) Python always opens `module.py`, file Open cannot jump by letter and number/letter badges are useless [EG2497]; (4) Spreadsheet edit under TOOLS [HP16; HP65]; (5) two-stage PAGE UP/DOWN [HP16]; (6) only two tab labels visible, hiding tabs 3–4 [TP2.20]; (7) Country must be UK for UK ordering/exam mode [UK]; (8) FORMAT menu behind SHIFT by default [TP2.00]; (9) no Casio Basic/add-ins, ~4.5 MB storage [HP16; EG2507]; (10) 2.00 localized popup clipping [TP2.10].

---

## 6. Strengths vs complaints

| Area | Strengths | Friction |
|---|---|---|
| Menus | Option numbers + Catalog History/pinning are "big improvements over fx-991CW"; clearer than CG50 [HP16; HP65; CC] | Deeper hierarchy/more keypresses [HP16]; only 2 tabs visible [TP2.20]; TOOLS order differs vs Graph Math+ [EG2507] |
| History / FORMAT | Highlight+EXE copies; one-press S⇔D toggle with swap setting [CC; TP2.00] | Format menu "relegated to secondary"; default differs from Graph Math+ [TP2.00] |
| Tabs | Clear wizard/views model; graph hiding [M; CC] | Eats ~1/8 screen [HP16]; Spreadsheet right-tab shortcut [HP65] |
| Keys | Feel, contrast, convex round keys, PAGE keys, DMS shortcut [ED; HP16; CJ] | Polarizing/rotating keys; layout missed opportunity [CC; HP16; HP65] |
| Units | Wide unit list | Three Catalog trips; "worst I've seen" [HP16; CC] |
| Catalog | Comprehensive, categories, All, pin history [M; UK] | No top-level Symbols; unit conversion buried [TP2.00; EG2507] |
| Python | Tab-to-run, syntax colors, autocomplete, getkey, smaller font [EG2497; CC] | Always module.py; no alpha file search; autocomplete can't disable; Shell reset; no persistent program data [EG2497; HP16] |
| Spreadsheet | Fill, Sequence, formatting, stats [M; HP65] | OK doesn't edit; overloaded OK/EXE/right-tab; CSV numeric only; no financial/date functions [HP65; HP16] |
| Platform | 20 apps; E-CON5, Screen Receiver (2.10), Finance redesign + Dutch (2.20) [TP2.10/2.20] | No Basic/SDK, ~25 % of CG50 storage, 3-pin only for exam, no linear I/O, e-Activity gone [HP16; EG2507; TP2.00] |

---

## 7. Actionable recommendations for pop!calc

**Current UI (read-only inspection):** `Application::render()` at 854×480 draws a 34 px dark status bar ("pop!calc", RAD/DEG, SHIFT/ALPHA, battery), blue page title at y=50, light-gray background (`0xef7d`), dark ink (`0x10e5`), blue accent (`0x25b8`), gray selection (`0xdedb`), and a static 26 px footer hint strip. Apps is a 3×4 text grid numbered 1–12; Settings/History/Functions/Graph/Table are separate pages. Keymap (49 keys): SHIFT+ALPHA opens Tools; HOME toggles Apps from Home; Shift+HOME opens Apps; Shift+ANS History; GRAPH toggles Graph→Table; EXACT toggles exact/approx; SETTINGS opens Setup. Two constraints: **no TAB or PAGE keys** physically, and **ALPHA letters share number keys** (so option letters must show honest chords or be digit-only). Key code: `ui.cpp:1038–1417` (render), `216–479` (key), `14–31` in `ui.hpp` (Page enum), `firmware/docs/popcalc-keymap.md`.

### P0 — adopt first

| # | Pattern | Concrete pop!calc spec (854×480; 384×216 equiv. in brackets) | Wiring / files |
|---|---|---|---|
| P0-1 | **CG100 status bar** | Black bar ~48–50 px [23 px]. Left: battery icon; centre: mode cluster `DEG/RAD/GRA`, `NORM1`, `SHIFT`, `ALPHA`, `α-LOCK`, `EXACT`; right: contextual hint. Drop permanent "pop!calc" wordmark (move to Get Started). In transient modes replace the cluster with CG100-style hints (`[TOOLS] Edit/View`, `[OK] Paste`, `[OK] Confirm / [AC] Cancel`). | `ui.cpp:1050–1080`; add `status_hint_` set in `key()`. |
| P0-2 | **Bottom tab bar** | Black bar 46–48 px [22–23 px]: `\|←` gutter, two broad tabs, `→\|` gutter. Active = white fill, black text, chevron right edge; inactive = black, white text. Since no TAB keys exist, bind **SHIFT+◀ / SHIFT+▶ = previous/next tab** in tabbed apps (today SW25/SW29 shifted duplicates unshifted arrows) and keep GRAPH cycling views. Real tabs only: Graph & Table `Function→Graph→Table` (cyclical; hide bar on Graph, reveal via SHIFT+▶/GRAPH with status-bar glyph); Equations `Editor→Result`; Matrix `Editor→Result`; Statistics `List→Setup→Results` (one-way). No fake tabs on Calculate. | Replace static footer `ui.cpp:1412–1414`; per-page tab state; update `popcalc-keymap.md`. |
| P0-3 | **Option numbers everywhere** | Circled `1…n` left of every row in Tools, Settings, confirms, Format menu, choice lists, Catalog categories. Selected row black/white with inverted circle. Digits 1–9 activate directly. Toggle `Show Option Numbers` (default On) at Settings bottom; dim numbers on numeric-value rows. | Tools/Variables render, Settings `1369–1381`, History confirm `286–305`, Functions `1214–1222`. |
| P0-4 | **Popup-over-scrim dialogs** | Centred white rounded dialog (~75–85 % width), bold centred title, 4-px checkerboard scrim (or dark stipple) preserving the page behind. Rows: label left, value right, `›` submenu, pill switch, dotted separators. Confirms: `1 OK` / `2 Cancel`. Convert `Page::Settings`, Tools and errors into overlays. Errors: bold `Syntax ERROR` / `Math ERROR` + one-line explanation + `1 OK`, returning cursor to the fault. | Settings overlay rendered from any page; `render_context` popup; error modal. |
| P0-5 | **FORMAT on EXACT key** | SW44 stays exact↔decimal toggle, labelled `FORMAT` on-screen. **SHIFT+FORMAT** opens numbered format menu: `1 Standard/Decimal`, `2 Mixed/Improper`, `3 Sexagesimal`, `4 ENG`, `5 Reverse ENG`. Settings row `FORMAT Key: Toggle / Menu` (default Toggle). | `ui.cpp:444–445` `:EXACT`; add format command + settings field. |
| P0-6 | **History reuse** | Inline in Calculate: ↑/↓ on empty input browses history; OK loads highlighted entry into input; EXE on a highlighted result copies that result; EXACT copies exact form. History page keeps same grammar (OK recall, EXACT copy, DEL delete, AC then OK clear with numbered confirm). | `ui.cpp:286–305`, `1202–1213`, Home history `1106–1113`. |
| P0-7 | **HOME grid, icons, badges** | 4×3 = 12 tiles/page with simple pixel icons (calculator, curve, sigma, grid, brackets, etc.), white circled badges `1–9` + `A–C` (`ALPHA+A/B/C` legend for 10–12) launching directly for digits. Reorder like CG100's priority: 1 Calculate, 2 Graph & Table, 3 Statistics, 4 Equations, 5 Matrix, 6 Catalog, 7 History, 8 Variables/Memory, 9 Settings, A Table/System, B Camera, C Photos; move Key Test/Diagnostics under System/Tools. Selected tile: black rounded box behind icon. Scrollbar if >12. | `ui.cpp:1114–1128`; key handling `262–284`. |
| P0-8 | **First-use wizard + Get Started** | After reset/first boot, 5-step modal with progress dots: Language → Country/Region (optional; reorders HOME/Catalog) → Brightness ◀▶ → Power (Auto Off 10/60 min; Backlight 30 s/1/3 min) → Battery type (Alkaline/Ni-MH) → Done; persist. HOME+SETTINGS opens **Get Started**: QR placeholder, 8-char Device ID, firmware version, brightness ◀▶, `1 Close`. | New onboarding state in `Application`/`Runtime`, persisted in session storage; SETTINGS key branch on Home/Apps. |
| P0-9 | **One-dialog unit conversion** | Do not copy CG100's three-trip flow. `Convert` dialog: `Value`, `From` unit, `To` unit grouped by category (✓ selected), live preview `25.4 cm = 10 in`, OK inserts/converts. Reachable from Catalog ▸ Unit Conversions, TOOLS, and an advertised chord. | Extend `Page::Functions` catalog + expression grammar; modal in Tools. |
| P0-10 | **Contrast, color-independent cues, recovery** | Pure black/white body and tabs; keep blue accent, reserve red for errors/delete, green for charging/success. Never color-only: selection = inverse + check/bullet; active tab = white fill + chevron shape; exam = border + text/flag icon; battery = icon + `LOW` label ≤15 %. `SHIFT`/`ALPHA`/`α-LOCK` shown as words. | Palette `ui.cpp:1043`; exam/restricted rendering. |

### P1 — high-value polish

1. **Contextual TOOLS popup:** Calculate (`1 Delete Line, 2 Delete All, 3 Copy, 4 Paste`), Graph (`1 View Window, 2 Zoom, 3 Trace, 4 Pan, 5 Delete Function`), Table (`1 Set Table Domain, 2 Row Add/Insert/Delete, 3 Store List`), Statistics (`1 Sort, 2 Edit, 3 Delete`), Equations (`1 Solve, 2 Differentiate, 3 Integrate, 4 Simplify`). Show `…` on rows with extra actions [M p.12].
2. **Graph & Table flow:** View Window dialog on draw (`Show V-Win Settings` On default; presets Standard/Trig/Square); `Out of Drawing Range` dialog `1 View Window / 2 Auto Zoom / 3 Cancel`; function-row color/line-style/visibility icons (reuse the four curve colors); edit mode commits with EXE, cancels with BACK [M p.77–83].
3. **Table domain dialog:** numeric fields `Start / End / Step` with lightweight validation; optional split graph+table view.
4. **Catalog beyond CG100:** numbered categories; `History` with TOOLS pin/unpin (10 recent, pinned first); `All` letter jump (already ALPHA prefix search) + a top-level popular-symbols list (CG100 omits it); remember last category; syntax/description hint line for highlighted item.
5. **VARIABLE viewer:** show `A–Z` with current values/expressions inline; OK inserts; STO then OK stores Ans; reachable via TOOLS and a chord (e.g. long-press STO) without visiting Apps.
6. **Input & error rigor:** large right-aligned underlined numeric fields with bracketed range hints (`[-10, 10]`, `[1~999]`); validation inline; dialogs auto-size/wrap for localized text (avoid 2.00 clipping); filename dialog `File Name:` style.
7. **Tab position cues:** with ≥3 tabs keep two names visible but add a subtle `1/3` dot or `‹ Setup · Results ›` cue; when tabs are hidden on Graph show restore glyph in status bar.
8. **Cell editing rule:** OK on Matrix/Statistics cells enters edit; EXE commits and moves down (Cursor Moves setting) — avoids CG100 Spreadsheet complaint.
9. **Settings architecture:** two layers only — app Settings popup (common General rows appended: Angle, Display, Exact/Format, Show Option Numbers, FORMAT Key) and System page (Language, Country, Brightness, Power, Battery, Reset, About). Right-aligned current values.
10. **Key Help + Input Descriptions:** TOOLS/long-press OK overlay listing keys valid in the current app/tab (Geometry's Key Help pattern); parameter help lines in forms (Distribution's Input Descriptions).
11. **One-press page scrolling:** jump a full page immediately (do not copy CG100's two-stage PAGE UP/DOWN); bind `ALPHA+▲/▼` or repeat-friendly chord since no Page keys exist, and advertise it in the status hint.

### P2 — stretch

* **Country/curriculum profiles** (International/UK/US) reordering HOME/Catalog on first-run Country [M p.252].
* **In-place selector rows:** ◀/▶ cycles values directly on highlighted rows with small chevrons; numbered popup stays via OK/TOOLS (2.20 Finance compromise) [TP2.20].
* **Pinning/recent** for Catalog and HOME.
* **Color/style picker** with 7 swatches + line styles and text labels beside colors.
* **Get Started QR/ID** using real docs URL + serial; USB drive/OS-update UX.
* **Offline help popups** per app and error-table lookup.

### What NOT to copy

(1) Three-trip unit conversion. (2) Showing only two tab names in 3–4-tab apps with no position cue, or letting the tab bar eat 10 % of height. (3) Two-stage PAGE UP/DOWN. (4) Hiding cell edit behind TOOLS and overloading OK. (5) Always opening `module.py` and file pickers without alphabetical search. (6) Fixed-size localized popups that clip. (7) Ambiguous duplicate option names ("Sci Notation"). (8) Removing linear input/Basic/add-ins or burying `Show Option Numbers`/`FORMAT Key`. (9) Showing option letters A–L without modifiers if the keypad lacks direct legends — pop!calc must show real chords (`ALPHA+A`). (10) Flipping FORMAT defaults between OS versions; keep CG100's Toggle default and expose the menu via SHIFT + Settings.

---

## 8. Screenshot references (manual PDF pages)

Extracted set: `...\cg100-research\shots\sNNNN_pPPP.png` + `meta.json`. Pages with captures useful for dataset matching:

| Pattern | Page(s) | Capture contents |
|---|---|---|
| HOME 4×3 grid, badges, black selected tile, scrollbar | **9** | International HOME page 1; Calculate–Python |
| Calculate input/result, `Calculation \| Vector` tab bar, arrow gutters | **9** | Natural fraction+root expression; active white tab, `\|←`/`→\|` |
| Distribution Select / Setup / Results | **9, 55, 56, 57** | Blue titles, Selected row, form with colon alignment/toggle/chevron, shaded curve, status hint `[TOOLS][OK]` |
| Settings popup over checkerboard, numbered rows, pill switch, scrolling popup | **12, 13** | Statistics Settings; Calculate Settings (`√π Result` switch, `Show Option Numbers`, `FORMAT Key`) |
| Confirm dialog `1 OK / 2 Cancel` | **13** | `Reset OK? / Settings` |
| History highlight/copy state | **17** | Selected result `252π` inverted |
| Statistics List Editor + `Select Type:` radio popup | **31, 32, 33** | List 1–4, SUB row, black active cell; check-marked popup |
| Graph&Table graph, `Graph \| Table` tabs, cyan grid/blue+red curves | **77, 82, 83** | Function→Graph→Table flow; hidden-tab status glyph |
| Equation Editor/Result | **119** | Blue `anX+bnY=cn` header, X/Y result |
| Python Editor/Shell tabs, syntax colors, character strip | **123, 125** | `module.py` editor with line numbers; Shell strip |
| Financial list + Setup form | **148** | Financial\|Setup tabs, big blue titles, Simple Interest setup |
| Geometry canvas + measurement box/icon palette | **159, 174** | Yellow `3.08` value box with lock, icon palette popup |
| Geometry Key Help / Spreadsheet blue headers + text-cell bars | **187** | Spreadsheet grid with blue headers |
| Prob Sim list + `[1~999]` input dialog | **195** | Probability Sim list; Number of Trials dialog |
| E-CON5 Preparation/Analysis, Setup popup, file dialog | **202, 208, 222, 223** | Measurement Method form; numbered Setup popup; `File Name:` dialog; analysis graph/table |
| Memory tabs, System Manager list | **246, 251** | Blue titles, colon-aligned byte counts, icons; System list |
| Exam mode manager / Apps & Functions | **255** | IB/Netherlands/Portugal/UK/Texas list |
| Catalog History/pin + category lists | **273** | Pinned history, category lists |

External visual references: Calculator Culture review (`uhIl-BgD1_s`: UI 3:54, Calculate 5:00, apps 10:07, Python 23:04); TI-Planet `t=27228` (2.10 screens, popup clipping examples, Settings/number-key options) and `t=27477` (2.20 Finance 3-tab in-place selectors, images 25543–25565; Dutch language); e-Gadget 2507 (HOME pages 1–2, ×10ˣ/FORMAT settings); Casio UK getting-started blog (UK flag HOME capture); Casio JP `K-143` (keyboard/labels/font/tabs/popup photos).

---

## Sources

* Manual v2.20 EN: `https://www.casio.com/content/dam/casio/global/support/manuals/calculators/pdf/2022/mutual/f/fx-CG100_1AUGRAPH_Soft_v220_EN.pdf`; HTML `https://support.casio.com/global/en/calc/manual/fx-CG100_1AUGRAPHv220_en/`
* Calculator Culture: `https://www.youtube.com/watch?v=uhIl-BgD1_s`
* Eddie's blog: `http://edspi31415.blogspot.com/2025/04/casio-fx-cg-100-in-pictures-and-first.html`
* TI-Planet: `https://tiplanet.org/forum/viewtopic.php?f=51&t=26914`, `...&t=27228`, `...&t=27477`
* e-Gadget: `https://egadget.blog.fc2.com/blog-entry-2507.html`, `-2497.html`, `-2510.html`
* Casio JP developer interview: `https://www.casio.co.jp/topics/article/2025/K-143`
* Casio Education US: `https://www.casioeducation.com/graphing-calculators/fx-cg100`
* Casio Education UK: `https://education.casio.co.uk/classwiz-graphic/`, `/blog/your-guide-to-getting-started-with-the-fx-cg100`, `/classwiz-graphic-faq`, `/support/os-files/os-files-os-files-cg100-os`, `/blog/unpacking-everything-thats-new-on-the-fx-cg100/`, `/blog/sharing-teachers-latest-views-on-the-fx-cg100`
* HPMuseum: `https://www.hpmuseum.org/forum/thread-23716.html`, `https://www.hpmuseum.org/forum/thread-23465.html`
* Reddit snippets (`r/calculators` threads `1lk5noa`, `1ukyf13`, `1ixnfvo`, `1ksujvi`); Casio OS listing `https://edu.casio.com/intl/support/downloads`
