> **Current revision:** see [CG100-familiar UI overhaul](cg100-ui-overhaul.md) for the current CG100-style chrome, HOME grid, tab/popup grammar, option numbers, and 28 apps (Distribution, Spreadsheet, Dyna, Conic, 3D Graph, Recursion, Num Ineq, Python-lite, Base-N, Financial, Geometry, Database, Prob Sim, E-CON5 simulated, Memory file manager, Exam Mode, Vector, Unit Converter, Get Started/Wizard). The [feature-gap audit](cg100-feature-gap-audit.md) records implemented status and honest remaining limits per CG100 app. Sections below describe earlier phases and remain useful for legacy command/API details.
>
> Phase 13 supersedes the earlier RAM-only/session and keyboard limitations below where implemented. Use [popcalc-keymap.md](popcalc-keymap.md), [persistence.md](persistence.md) and [embedded-runtime.md](embedded-runtime.md) for current runtime behaviour. TOOLS opens contextual tools; SHIFT+ALPHA toggles A-LOCK; keyed long calculations run through a worker; hold HOME exits key diagnostics.

# Calculator UI and developer commands

From repository root, stop any preview before rebuilding on Windows:

```powershell
python firmware/tools/build_host.py
python firmware/tools/preview.py --port 8765
```

Open http://127.0.0.1:8765. Use `--resolution 1024x600` or `--resolution 1280x720` to preview larger buffers; default800×480. These modes do not select physical hardware. Host build/preview/tests use only Python's standard library plus the pinned local Zig compiler. [Tool setup](build.md) remains applicable.

The browser displays the shared C++ RGB565 raster, not browser-evaluated mathematics. Type an expression or click the49 approved physical keys. Host arrow/Enter/Escape/Backspace shortcuts generate corresponding physical-key taps when outside text/select controls. Primary workflow remains keypad-first:

- Casio fx-CG100-style navigation: HOME (SW1) opens the Main Menu tile grid from Run-Mat; Shift+Home opens it from anywhere and hold HOME works too. Top row is HOME/TAB◀/TAB▶/▲/PAGEUP (the keypad ON/OFF key is omitted; the side button owns wake/sleep). Arrows move within/across menu columns, OK opens the selected app. Apps in menu order: Run-Mat, Graph & Table, History, Catalog, Equation, Matrix, Statistics, Setup, Key Test, System, plus the pop!calc Camera/Photos extras. Programming and Files are unavailable, not pretend applications.
- Run-Mat (home page): type an expression, OK or = evaluates; the result line and bounded history appear below. Shift+ANS opens History; OK recalls an entry, EXACT copies its result, DEL deletes it.
- Shift+divide inserts a fraction with selected numerator. Type to replace, down selects denominator; up selects numerator. Shift+power inserts base/exponent slots. Left/right navigate individual source positions. Deletion removes selection or previous character. Exact toggles supported exact results and approximate display without rewriting historical results.
- Shift+ANS opens History. Up/down scroll; OK recalls expression; DEL deletes selected entry. Host commands can copy the result or confirm clearing all history. Variables A–Z are available through ALPHA; STO stores ANS in A. Arbitrary named variables/persistent variable files are not implemented.
- Functions is a keyboard-navigable insertion list, including binary-function commas and factorial/percent. Calls require closing parentheses and explicit multiplication.
- Graph & Table: STO cycles four function slots; use the editor then GRAPH to update the chosen slot. EXACT toggles its visibility; arrows pan and Shift+up/down zoom. Pressing GRAPH again switches to the TABLE tab (values of the visible functions at the viewport x-range in 11 steps, scrollable with up/down); GRAPH returns to the graph. Append `,[xmin,xmax]` to restrict a graph domain or `,[A=1,2,3]` for a parameter sweep (up to 4 variants); `graph plist <slot> <A-Z> <list 1..26>` uses the first four values of a statistics list. `table list <1..26>` selects a list-domain table (`table range` restores range mode; table Store-to-List follows the table domain). `table row add <x>`, `table row insert <row> <x>`, `table row delete <row>`, `table row edit <row> <x>` edit custom materialized rows (up to 64; `table delete` clears them; list-domain row operations edit the linked statistics list), also available in Table/Graph Tools. `graph style <slot> solid|dash|dot|thick` and `graph color <slot> blue|red|green|magenta|orange|cyan|yellow|gray|default` style individual slots; `graph link on|off` enables the Graph-Link crosshair and table-row highlight between the split table cursor and the selected graph; `graph active graph|table` switches the split active window (border/hint and arrow-key routing). Built-in presets `graph preset line|quadratic|vertex|cubic|sin|cos|tan <slot> ...` insert y=Ax+B, y=Ax^2+Bx+C, y=A(x-B)^2+C, y=Ax^3+Bx^2+Cx+D and y=Asin/cos/tan(Bx+C), also in Graph Tools. The `table` command opens the table, and `table <start> <step> <rows>` sets an explicit range. Browser graph controls expose all four inputs, grid/reset and local save.
- Equations: the CG100-style flow is Type → Unknowns/Degree/Setup → Editor → Result (Shift+Left/Right changes tabs; OK/EXACT advances/solves). Simultaneous supports 2–6 unknowns in a coefficient grid, Polynomial degree 2–6 shows quadratic discriminant and repeated-root `(MULT n)` counts, and Solver setup accepts an equation with `=` and solves one Newton root using the selected variable with Lft/Rgt residual reporting. Commands: `eq type simultaneous|polynomial|solver`, `eq unknowns|degree <2..6>`, `eq cell <row> <col> <value>`, `eq var <A..Z>|auto`, `eq bounds <lo> <hi>`, `eq guess <value>`, `eq solve`; quadratic results also show an `EXACT:` rational/radical/complex line for small integer-scaled coefficients (large coefficients bounded to ±10000). Quadratic/symbolic/polynomial/numerical tools remain in Tools/commands.
- Matrix: Mat A defaults to 2×2 (Mat B is the saved operand via tools); arrows select cells, enter an expression, OK saves, EXACT inverts. Statistics: values live in LIST 1 (up to 256); enter a value, OK appends, EXACT runs the 1VAR calculation (mean, median, Q1/Q3, min/max, sample/population variance and SD, n, Σx, Σx²). Numeric values are bounded and finite. Data/matrix files and multi-matrix keyboard workflows remain incomplete.
- Setup: Angle Mode cycles RAD → DEG → GRA (gradian: 200 gon per turn, affects sin/cos/tan and inverses), Display Format, Sig. Figures (1–17), Exact Mode, Save Session, Reset All, and the exam lock. Left/right or OK changes the selected row.
- Catalog: the function insertion list is grouped (TRIG, FUNCTIONS, HYPERBOLIC, PROBABILITY incl. nCr/nPr, ARITHMETIC, CONVERSION, SYMBOLS); ALPHA letters prefix-search within it.

Spreadsheet supports auto-recalculation and cursor-move settings via `sheet autorecalc|auto recalc on|off|toggle`, `sheet cursormove|cursor move on|off|toggle` and manual recalculation via `sheet recalc` (header shows `MANUAL` and `NOADV` when disabled; settings are RAM-only). `sheet format [A1:B2|current] fill=... fg=... align=... num=...` and selection-wide `sheet format next|align|number|reset` apply batch formatting to a cell or the current selection, with matching spreadsheet Tools entries.

Database supports `db category next|prev|all|<category name>` (or the Database Tools entry) to filter periodic-table elements by category; search and `db next` follow the combined filter. `db blurb` shows generated per-element prose (symbol, name, Z, category, period/f-block note, atomic mass and category description), also shown in element detail and zoom views; `db series next|prev|all|clear|<category>` (or the Database Tools entry) highlights matching series cells with orange borders. `db zoom on|off|toggle` opens a large periodic-element detail card with symbol, Z, name, mass, category and prose. Category filter and series highlight are RAM-only. Browser "Mathematics" controls apply supported symbolic/numeric operations to the main expression. Results include domain/convergence conditions. Unsupported forms stay explicit. Display preferences change angle/precision/format; “Save preferences locally” writes only on request. Graph save also writes only on request and is blocked in restricted mode. Files are under ignored `firmware/preview-session/`; restart restores these host preferences/graph configuration. Calculation history, variables and datasets remain RAM-only. User preferences/graph storage on ESP32-P4 are not wired to NVS yet.

Representative `/api/command` payload strings (same C++ dispatcher used by host tools):

```text
calc 1/3+1/6
exact
approx
expr (x^2+1)/(x+1)
edit up
edit down
insert x+2
precision 12
format engineering
store B 3
history
history copy
history clear confirm
function 1 x^2
function 2 sin(x)
show 2 0
viewport -10 10 -5 5
trace 2
table -2 1 5
root 0 2 x^2-2
derivative 0.5 sin(x)
integral 0 1 x^2
minimum -1 5 (x-2)^2
simplify (x^2-1)/(x-1)
diff sin(x^2)
integrate cos(x)
quadratic 1 0 1
matrix new 2 2
matrix set 1 1 4
matrix inverse
data add 3
stats
save settings
save graph
```

Developer diagnostics expose source-span cursor/anchor, AST count/validity, active application, frame/evaluation/dispatch timing, rendered dimensions and known static memory sizes. AST tree browsing, allocator tracking and selection highlighting remain incomplete. Screenshots come from native frame PNGs; integration tests exercise the HTTP/native path, not actual browser click automation.

The “exam” development command clears active history/variables/tools/graphs/dataset/matrix state and restricts save/radio/camera APIs. This does not prove physical isolation, secure memory erasure, authenticated persistent mode or examination approval. Charging remains blocked and all physical device status stays unavailable.
