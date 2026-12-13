> Phase 13 supersedes the earlier RAM-only/session and keyboard limitations below where implemented. Use [popcalc-keymap.md](popcalc-keymap.md), [persistence.md](persistence.md) and [embedded-runtime.md](embedded-runtime.md) for current runtime behaviour. SHIFT+ALPHA opens contextual tools; keyed long calculations run through a worker; hold HOME exits key diagnostics.

# Calculator UI and developer commands

From repository root, stop any preview before rebuilding on Windows:

```powershell
python firmware/tools/build_host.py
python firmware/tools/preview.py --port 8765
```

Open http://127.0.0.1:8765. Use `--resolution 1024x600` or `--resolution 1280x720` to preview larger buffers; default800×480. These modes do not select physical hardware. Host build/preview/tests use only Python's standard library plus the pinned local Zig compiler. [Tool setup](build.md) remains applicable.

The browser displays the shared C++ RGB565 raster, not browser-evaluated mathematics. Type an expression or click the49 approved physical keys. Host arrow/Enter/Escape/Backspace shortcuts generate corresponding physical-key taps when outside text/select controls. Primary workflow remains keypad-first:

- Casio fx-CG100-style navigation: MENU (HOME key, SW3) opens the Main Menu tile grid from Run-Mat; Shift+Home opens it from anywhere and hold Home works too. Arrows move within/across menu columns, OK opens the selected app. Apps in menu order: Run-Mat, Graph & Table, History, Catalog, Equation, Matrix, Statistics, Setup, Key Test, System, plus the pop!calc Camera/Photos extras. Programming and Files are unavailable, not pretend applications.
- Run-Mat (home page): type an expression, OK or = evaluates; the result line and bounded history appear below. Shift+ANS opens History; OK recalls an entry, EXACT copies its result, DEL deletes it.
- Shift+divide inserts a fraction with selected numerator. Type to replace, down selects denominator; up selects numerator. Shift+power inserts base/exponent slots. Left/right navigate individual source positions. Deletion removes selection or previous character. Exact toggles supported exact results and approximate display without rewriting historical results.
- Shift+ANS opens History. Up/down scroll; OK recalls expression; DEL deletes selected entry. Host commands can copy the result or confirm clearing all history. Variables A–Z are available through ALPHA; STO stores ANS in A. Arbitrary named variables/persistent variable files are not implemented.
- Functions is a keyboard-navigable insertion list, including binary-function commas and factorial/percent. Calls require closing parentheses and explicit multiplication.
- Graph & Table: STO cycles four function slots; use the editor then GRAPH to update the chosen slot. EXACT toggles its visibility; arrows pan and Shift+up/down zoom. Pressing GRAPH again switches to the TABLE tab (values of the visible functions at the viewport x-range in 11 steps, scrollable with up/down); GRAPH returns to the graph. The `table` command opens the table, and `table <start> <step> <rows>` sets an explicit range. Browser graph controls expose all four inputs, grid/reset and local save.
- Equations: enter f(x). STO differentiates, GRAPH requests the supported symbolic integral, EXACT simplifies; OK attempts one root in[-10,10]. Other brackets/coefficients are available through host tools/commands. This is not an all-root solver.
- Matrix: Mat A defaults to 2×2 (Mat B is the saved operand via tools); arrows select cells, enter an expression, OK saves, EXACT inverts. Statistics: values live in LIST 1 (up to 256); enter a value, OK appends, EXACT runs the 1VAR calculation (mean, median, Q1/Q3, min/max, sample/population variance and SD, n, Σx, Σx²). Numeric values are bounded and finite. Data/matrix files and multi-matrix keyboard workflows remain incomplete.
- Setup: Angle Mode cycles RAD → DEG → GRA (gradian: 200 gon per turn, affects sin/cos/tan and inverses), Display Format, Sig. Figures (1–17), Exact Mode, Save Session, Reset All, and the exam lock. Left/right or OK changes the selected row.
- Catalog: the function insertion list is grouped (TRIG, FUNCTIONS, HYPERBOLIC, PROBABILITY incl. nCr/nPr, ARITHMETIC, CONVERSION, SYMBOLS); ALPHA letters prefix-search within it.

Browser “Mathematics” controls apply supported symbolic/numeric operations to the main expression. Results include domain/convergence conditions. Unsupported forms stay explicit. Display preferences change angle/precision/format; “Save preferences locally” writes only on request. Graph save also writes only on request and is blocked in restricted mode. Files are under ignored `firmware/preview-session/`; restart restores these host preferences/graph configuration. Calculation history, variables and datasets remain RAM-only. User preferences/graph storage on ESP32-P4 are not wired to NVS yet.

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
