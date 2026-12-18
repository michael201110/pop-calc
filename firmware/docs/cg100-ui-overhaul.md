# CG100-familiar firmware overhaul

This revision overhauls the shared firmware UI and application set to make pop!calc feel
immediately familiar to someone coming from the Casio fx-CG100 / ClassWiz CG, while retaining
pop!calc's own features (Camera, Photos, battery/charging simulation, side wake button,
diagnostics, tap-to-calculate).

The 936 reference images stay local. The research notes include [`features.md`](../../docs/cg100-research/features.md) (full feature
inventory), [`ux_patterns.md`](../../docs/cg100-research/ux_patterns.md) (measured patterns and
P0/P1/P2 guidance), and [`ui_measurements.md`](../../docs/cg100-research/ui_measurements.md).
See [Home](international-home.png), [Calculate](calculate.png), [Distribution](distribution-list.png)
and the [remaining gaps](cg100-feature-gap-audit.md).

## 1. Interface

Four proportional DejaVu Sans faces complement the fixed-cell equation editor. Run
`python firmware/tools/gen_ui_assets.py` with Pillow and matplotlib to regenerate
the 4-bit font and icon masks. The target reads them from constant storage.
Opaque dialogs skip the underlying app render. Stored worksheet colours stay independent of UI accents.

## 2. Home

Home opens the sole [CG100 International layout](https://support.casio.com/global/en/calc/manual/fx-CG100_1AUGRAPHv210_en/index.html).
Use arrows and OK, page keys, numbers or Alpha letters. Shortcuts work across pages.
Key Test captures keys until a long Home press. From the launcher, Home returns to Calculate.

| Shortcut | First | Second | Third | Fourth |
| --- | --- | --- | --- | --- |
| 1-4 | Calculate | Statistics | Distribution | Spreadsheet |
| 5-8 | Graph & Table | Dyna Graph | Conic Graphs | 3D Graph |
| 9, A-C | Recursion | Equation | Num Ineq | Python |
| D-G | Base-N | Financial | Geometry | Database |
| H-K | Prob Sim | E-CON5 | Memory | System |
| L-O | Exam Mode | History | Catalog | Matrix |
| P-S | Settings | Key Test | Camera | Photos |

### Distribution lists

Enter values in Statistics, then press Home and 3. Choose a distribution with OK.
Use Up and Down to select a field. Left and Right on Data cycle through Variable
and List 1-26. On Calculation choose mass or density, lower tail, inclusive upper
tail, interval or inverse CDF. Press Exact to calculate and Up or Down to page
through results. In interval mode each input is a lower bound with one common
upper bound. Inverse mode takes probabilities. Results preserve the source list.
The list belongs to the active statistics file. See the [Casio distribution guide](https://support.casio.com/global/en/calc/manual/fx-CG100_1AUGRAPH_en/JEAWSYinbyymsf.html).

## 3. Application features

| Area | Implemented in pop!calc | Notes / honest boundaries |
| --- | --- | --- |
| Calculate | Natural textbook layout, exact/approx, history browse/reuse, 26 variables/exact values, undo/redo, fraction/power editing, `FORMAT` view menu, complex arithmetic (`a+bi` / polar, `i`, trig/hyperbolic, `cis`, `polar`, `rect`), prime factorization, unit converter, vector calculator, symbolic/numeric analysis via Tools | Complex fallback produces rectangular or polar text; `ANS` stores the real part when result is purely real. Polynomial/factor limits documented in module headers |
| Graph & Table | 20-slot mixed Function/Graph/Table app: `Y=`, `r=`, `X=`, parametric `Xt,Yt` and 8 inequality types; colour/visibility chips; Graph Solve (root/min/max/intersection/integral/y-intercept/x-cal); Modify alpha coefficient; Sketch (clear/point/line/circle/v-lines/h-lines/text/tangent/normal); inequality Union/Intersection hatched fills; split Table-with-Graph; table column Store-to-List (List 2–26); pan/zoom/trace; slots 1–4 keep async sampling | Mixed/extra slots draw synchronously; built-in presets, linear/point-slope templates, domain/parameter/list inputs, line-style/colour overrides, Graph-Link crosshair, active-window switching and custom/list row add/insert/delete/edit are implemented (pass 26-30); no free-form template editor; row operations are command/Tools-driven and RAM-only |
| Equation | Editor/Result tabs; quadratic (shows discriminant Δ), numeric root/solver, symbolic simplify/diff/integral, cubic roots, 2×2 linear system | General n×n (1–8) systems and degree 1–8 polynomials are available through `simul`/`poly` commands |
| Matrix | Editor/Result tabs; 1–8 × 1–8 matrices, cell editing, inverse/transpose/determinant/add/subtract/multiply/solve, operand B save/load | Result tab shows operation output and matrix |
| Statistics | List/Setup/Graph/Results tabs; **26 lists per file**, each supporting up to **999 values**, across **6 switchable list files** (shared **2,048-value** global budget across all files; List 1 no longer capped at 256 and Lists 2-26 no longer capped at 64); 6-column pages (Lists 1-6, 7-12, 13-18, 19-24, 25-26) following active list and **scrolling 8-row view** (`stats row`, UP/DOWN) with actual row numbers; LEFT/RIGHT list selection; **list copy/transfer/move/swap** at 999 values; `list seq <list> <count> <start> <step>` sequence fill; per-list sub-names/colours for all 26 lists; sort/delete/get/clear for Lists 1-26; configurable **X List / Y List** driving 2-var regression, save-function, residuals and scatter/XY-line graphs; 1-var/2-var summary and **9 graph types** (box, histogram, broken line, pie, bar, normal probability, normal density, scatter, xy line), **independent Graph1-3 setups** with keep-type sentinel, **11 regression models** (linear, quadratic, log, exp, power, cubic, quartic, med-med, sinusoidal, logistic, exponential base), Z/t/F tests, 2-proportion Z, chi-square GOF/two-way, one-way ANOVA, **two-way ANOVA with replication**, linear-regression t, Z/t confidence intervals, **save regression function / residuals in list (2-26)**, Tools commands; statistics computations (`statistics()`, regression, residuals) now handle up to 999 values; **compact L3 base64 session encoding** with automatic shorter `L2` fallback and `L2`/legacy-5-list read compatibility; all 26-list files, metadata, X/Y selection and graph setups persisted in session v19 | Each list holds up to 999 values, but all six files share a **2,048-value global in-memory/session budget** (boundary returns Blocked) to keep Application heap use and the 32,768-byte session envelope bounded; full dense 26x999x6 capacity is not represented; no batch multi-list operations UI beyond commands, custom graph styling/outlier options, test graphs/result-save-in-list, sinusoidal/logistic initial-guess controls, or all Casio error guard rails |
| Distribution | Select/Setup/Results tabs; Normal, Student-t, Chi-square, F, Binomial, Poisson, Geometric, Hypergeometric; parameter editing, PDF/PMF, CDF, upper tail, inverse CDF, curve plot with x marker | Uses `distributions.hpp` (regularized incomplete gamma/beta, Acklam+Halley normal inverse); validated bounds |
| Spreadsheet | **Sparse A1:Z999 grid** (999×26 addressable, **heap-backed vector** sorted row-major with binary-search lookup, bounded to **4096 populated cells** and a **16 KiB raw cell-text budget**, 128-byte cell cap) with scrolling 8×8 viewport around selection/range; direct OK edit box (128 chars); formulas with relative/`$` absolute refs, case-insensitive `SUM/AVERAGE/MIN/MAX/COUNT` + `CellSum/CellMean/CellMedian/CellMin/CellMax/CellCount/CellProd`, `CellIf` numeric/string branches; insert/delete row (1–999) or column (A–Z) shifting; range sort ASC/DESC; multi-cell range selection (`sheet range`/`sheet select A1:B2`) and rectangular copy/cut/paste block (up to 128 cells, relative/absolute formula translation + style copy, destination overwrite); formula/value display toggle; store cell→variable, recall variable→cell, cell-reference grab; CSV export/import (quoted fields, comma/semicolon, CRLF, beyond legacy 12×8); CSV save/load; native `.SHEET` v2 save/new/open/delete (v1 still reads); range fill/sequence fill; cell fill/char colour/alignment/number format; Statistics tab; compact **S4 varint + base64** session payload in **SESSION 9** (with v5–v8 inline sheet record restore compatibility) `sheet_session_bytes` JSON estimate; auto-recalc toggle (`sheet autorecalc|auto recalc`), manual formula cache (`sheet recalc`, header `MANUAL`), cursor-move setting (`sheet cursormove|cursor move`, header `NOADV`) and selection-wide batch format cycles (`sheet format ...`); Tools actions | Heap-backed cells grow only with actual data (Application object shrinks; worst-case 4096-cell vector + 16 KiB text remains a bounded heap budget) and the 128-cell clipboard stays bounded; sparse storage is capped at 4096 populated cells / 16 KiB raw cell text rather than the full dense 999×26/25,974-cell sheet, and the 32,768-byte session envelope limits how many large cells can be persisted at once (typical 2028-cell sheet fits; oversized full sheets are refused visibly by the session envelope guard); formulas are bounded double arithmetic; auto-recalc and cursor-move settings are RAM-only (not session-persisted); no named ranges/insert-cell dialog or full colour-picker UI beyond Tools/commands |
| Dyna Graph | Function/Setup/Graph tabs; expression with live coefficient variables A/B/C, varied-variable + start/end/step/current, **auto play/stop**, **loop on/off**, **speed x1..x4**, **coefficient stepping tick** (`dyna play|stop|tick|loop|speed`), Setup rows for auto/loop/speed, graph pan/zoom/reset, on-graph PLAY/STOP/LOOP/SPEED status | Auto-play advances on explicit tick/key events rather than a host timer; single varied coefficient A/B/C track only |
| Conic Graphs | Setup/Graph/Solve tabs; Circle, Ellipse, Parabola, Hyperbola with parameters, pan/zoom/reset, orange Graph Solve markers; Solve report covers center/foci/vertices/radius/axis/directrix/asymptotes/eccentricity/latus rectum/intercepts; `conic solve` command | No polar/parametric templates, Modify/trace/sketch tool set |
| 3D Graph | Function/Graph tabs; z=f(x,y) (lowercase/uppercase X,Y,Z), sphere, cone, saddle, cylinder, plane templates; **software shaded rendering** (depth-sorted filled triangles, view-space diffuse + Blinn specular shading on two-sided normals, **5 lighting presets** Studio/Headlight/Directional/Ambient/Rim, **projected floor drop shadows** with on/off toggle, **ray-marched self-shadowing** `graph3d selfshadow on|off` with default off [12-step heightfield ray march toward world light, 0.30 occlusion factor on diffuse/specular, status `SS`, JSON `graph3d_self_shadow`, Tools entry], **5 procedural textures** None/Checker/Stripes/Bands/Rings via per-quad texture tint, **translucency opacity 10..100%** with RGB565 framebuffer alpha blending and `graph3d transparent on|off` preset; opaque shadow pass), Wire / Shaded / Shaded+Wire styles; view presets ISO/FRONT/TOP/SIDE; orbit/yaw/pitch keys; auto-rotate toggle + tick; cross-section z/x/y overlay and analytic report for all templates (marching-squares contour for f(x,y)); trace point marker; **intersection curves** for heightfield pairs, function-vs-expression and **bounded general implicit-surface `graph3d intersect imp <F(x,y,z)>`** (arbitrary implicit expression solved on heightfield or parametric sphere/cylinder grids, up to 64 magenta segments + ranges report), plus analytic sphere/cone/cylinder/plane pair reports; clipped wireframe inside plot box; commands `graph3d ...`; session v19 persists style/light/shadow/self-shadow/texture/alpha/result/curve segments | Fixed single-projection floor shadow and bounded 12-step ray-marched heightfield self-shadowing only (no true light-space shadow maps, soft shadows, or self-shadowing on convex templates); procedural flat-shaded quad textures only (no UV-mapped bitmap/image textures, HDRI or bump maps); translucency uses painter-order triangle blending (no per-pixel depth peeling or order-independent transparency); implicit intersections are bounded parameter/XY grid contours (no general implicit-implicit 3D curve solver); auto-rotate advances on tick/key events rather than a host timer |
| Recursion | Sequence/Table/Graph tabs; Arithmetic, Geometric, Linear recurrence, Fibonacci (corrected sequence); sum display/table column; Graph modes Points/Joined plus phase graph (Fibonacci) and web/cobweb graph (first-term recurrences); `rec graph`, `rec mode`, `rec sum`, `rec values` commands | Single sequence only (no simultaneous u/v/w pairs), no list store/table-graph split/sketch |
| Number Ineq | Setup/Result tabs; degree 1–4 (command supports up to 8), relation `< <= > >=`, coefficient entry, sign-chart interval result | Numeric double roots/interval endpoints |
| Python | Editor/Shell tabs; bounded **PyLite** subset (variables, loops, if/elif/else, functions, lists, strings, math, deterministic random, drawing/turtle commands), run via EXACT/tab, output console + simulated 192×384 canvas; storage new/save/open/delete files, 300-line/255-char/ASCII/8192-byte validation, calculator-variable import bridge (`python var get`), Python Tools entries | Not full MicroPython: no imports/classes/dicts/closures/exceptions; still bounded steps/output/draw and no direct list/matrix bridge; editor lacks autocomplete/character palette/jump/shell history heap semantics |
| Base-N | 32-bit DEC/HEX/OCT/BIN calculator with base-prefixed literals, + - * / %, bitwise & \| ^ ~ << >>, AND/OR/XOR/NOT, FORMAT base cycling, simultaneous four-base + grouped binary display, signed two's-complement decimal | Unsigned wraparound semantics; no exponentiation |
| Financial | 9 modes: Simple Interest, Compound Interest, Cash Flow (NPV+IRR), Amortization, Interest Conversion, Cost/Sell/Margin, Days, Depreciation, Bond; Financial/Setup/Graph/**Table** tabs; **Solve For/Target Result** setup rows with bounded numeric bracketing+bisection solver (`finance solvefor <field> <target>`) for continuous unknowns; **paginated amortization schedule table** (10 rows/page, period/payment/interest/principal/balance); **bond memo** output (price, coupon, number of coupons, total/PV coupons, PV face, 182.5-day coupon period) and `finance coupon days <ppy>` tool; formula results and balance preview; Tools entries | Formulas match `finance.hpp` documented conventions; solver is bounded numeric bisection (discrete fields like periods/day-count/depreciation-year may have no continuous bracket); no banking/rounding or day-count-convention compliance, no full 30/360 vs actual calendar coupon dates |
| Geometry | Bounded 16-shape scene with grid and dynamic measurement box; templates plus arbitrary Point/Segment/Line/Ray/Vector/Circle/Polygon/Regular polygon and **Stroke** (2-16 points) with **cubic Bezier sampling** (`geom stroke`, `geom bezier`); pointer cursor, hit-select/freehand point add, pointer **drag-stroke/object drag**, vertex move editing (including stroke vertices), 4-step undo / 2-step redo, static labels (16 chars), **live expression labels** (x/y, slider S, A-Z variables, 32 chars), bounded slider with on-canvas track, **measurement box with 18-glyph vector icon palette** (Coordinates, Distance/Length, Slope, Angle, Supplementary Angle, Radius, Circumference, Perimeter, Area, Equation, Vector components, Tangency, Congruence, Incidence, Rotation angle, Scale of dilation, Label/Text, Expression; deterministic 12x12 glyphs, contextual active-icon mask highlighted yellow, per-line measurement icons, word-wrapped rows; JSON `geom_measure_icons=18`/`geom_measure_icon_mask`), **animation timeline** now with **multi-object keyframe tracks** (`geom track add <obj> <steps> <dx> <dy>`, `geom track key <slot> <frame> <dx> <dy>`, `geom track select|remove|clear`; up to 4 tracks x 3 keyframes with linear interpolation, shared pause/resume, loop, speed 1-8, seek/step/tick and multi-lane on-canvas timeline; single `geom animate` creates a 2-key track), **background image import** for ASCII P2/P3, binary P5/P6 PGM/PPM, uncompressed 24/32-bit BMP, **baseline JPEG** (reusing the bounded preview decoder), and **1/2/4-bit gray/indexed plus 8-bit/16-bit PNG** (gray/RGB/indexed/RGBA; indexed 8-bit; 1/2/4-bit samples MSB-packed; 16-bit samples use high byte; non-interlaced and **Adam7-interlaced**; stored/fixed/dynamic DEFLATE; inflate bounded to 40,000 bytes) max 64x64 downsampled to 32x32, raw binary storage via `\xHH` plus `memory savehex`/`memory appendhex`; **bounded background crop and transform controls** (`geom bg crop X0 Y0 X1 Y1` normalized 0..1 with min span 1/32, `geom bg crop reset`, `geom bg rotate 0|90|180|270`, `geom bg angle <deg>|reset` (-360..360), `geom bg scale X [Y]|reset` (independent X/Y 0.125..8), `geom bg shear SHX [SHY]|reset` (-1..1, det >= 0.25), `geom bg pan PX [PY]|reset` (-1..1), `geom bg flip h|v|both|reset`, `geom bg transform reset`, rendered with inverse scale/rotation/quarter-turn/flip/crop mapping and bilinear resampling, shown in label/JSON); modes Grid/Off/Image/Image+Grid and tone; hide/show, palette colour/style, lock constraints; constructions/transforms; delete, key help; **GEO4** serialization in session v19 (GEO1/GEO2/GEO3 still read); Tools/commands | Measurement icons are a deterministic palette/active-mask indicator, not per-icon interactive constraint/lock/paste actions; JPEG limited to baseline (no progressive JPEG); PNG supports 1/2/4-bit gray/indexed plus 8/16-bit gray/RGB/RGBA across non-interlaced and Adam7 (no animated PNG); image transforms are limited to normalized rectangular crop, quarter-turn/arbitrary-angle rotation, independent X/Y scale, bounded shear and pan plus H/V flips with bilinear resampling (no perspective or bicubic resampling); tracks are bounded to 4 objects x 3 keyframes with per-track easing (linear/in/out/in-out/step) and a selected keyframe table (no arbitrary bezier easing or keyframe lists beyond 3 keys/track); strokes/polygons bounded to 16 shapes, 8 polygon vertices and 16 stroke points; images bounded to 6144-byte storage and 64x64 source |
| Database | Full 118-element periodic table in real 18-column periodic layout with category tints, selection, name/Z/mass, store mass to variable; 35 CODATA constants with symbols/names/values/units, store constant to variable A-Z; **three tabs** Periodic Table / Constants / **My Drawer**; **search/filter** across element symbol/name/category/Z and constant symbol/name/unit/value via `db search|filter <query>`, `db search clear`, filtered `db next [±1]` with dimmed non-matches and filtered constant list; **editable atomic weights and constant values** (`db weight <value>|reset`, `db const set <value>|reset`, up to 8 overrides each, marked `*` with CODATA original shown, honored by store/export); **My Drawer** pins up to 12 elements/constants (`db pin`, `db unpin`, `db drawer|mydrawer`, `db open <slot>`); **spreadsheet export** (`db export elements|constants` -> PERIODIC 595 cells / CONSTANTS 144 cells); per-element prose (`db blurb`, element detail and zoom views) and series highlight (`db series next|prev|all|clear|<category>`, orange periodic-cell borders, JSON `db_series`); session v20 persists search, edits, drawer, category filter and series highlight; Tools entries | Data tables in `database_data.hpp`; no element images or curated long encyclopedia prose (per-element prose is generated from metadata/category); no category-picker menu, custom dataset import or custom element entries |
| Prob Sim | Coin, Dice, Spinner, Marble, Card, Random Numbers; trials 1–999, **per-type settings** (coin bias 0–1, dice faces 2–12, spinner segments 3–12, marble colors 2–8, random max 2–12), **PRNG seed** (reproducible runs), **refresh rate 1–10** with incremental `probsim tick`, setup rows for type parameter/seed/refresh, bar chart result, run/rerun, store counts to LIST 1; Tools entries | Deterministic xorshift PRNG for repeatable lab demos, not cryptographic; card/marble models remain uniform buckets (no multi-column/weighted cards), no continuous animated timer |
| E-CON5 | Preparation/Analysis tabs, measurement method (sine/cooling/pulse), samples 8–48, simulated graph with N/mean/min/max | **Simulated data only** — pop!calc has no CMA/CLAB logger transport; UI explicitly labels simulation and C6 not connected |
| Memory | Variables / Main Memory / Storage Memory tabs; live Main Memory group summary; bounded virtual storage file manager (12 files, 10,000-byte content budget, validated names, folders) with save/load/delete/rename/mkdir; BACKUP.G4M save/restore of core state while preserving storage; storage file dispatch to CSV/SHEET/PY/G4M; session v20 persistence; `memory` commands | Virtual session-backed storage rather than host/USB filesystem; no `.g4p/.bmp/.g3p` capture files, USB @MainMem mirror, or backup of every CG100 group |
| Exam Mode | Mode manager (IB, Netherlands, Portugal, UK, Texas), two-step confirmation, coloured screen border, app restrictions matrix, Settings exam lock integration | Software simulation/policy; hardware exam witness remains an unqualified pop!calc gate |
| Settings | Two-column option-numbered popup: Angle, Display Format, Sig Figures, Exact Mode, Save Session, Reset All, Get Started, Auto Power Off, Backlight, Brightness, Complex Mode, FORMAT Key, Show Option Numbers, Country, Language, Battery Type, Start Exam Lock | Brightness/power/battery/language/country settings persist and display; host hardware brightness and translations are not fabricated |
| Catalog / History / Key Test / System | Function catalog with groups + ALPHA prefix search + direct option digits; history list; key diagnostic; System diagnostics with battery/camera/photos/memory status | Diagnostics remain honest about host simulation |
| Camera / Photos | Retained pop!calc extras: extend/retract/stop/capture requests, live motion/position state, photo catalog/verify/delete/preview with pixel-compatible 24,92,752×288 preview box | No physical camera capture image is fabricated |
| Format menu / Help / Wizard / Get Started / Vector / Converter | Popup overlays described above; Vector calculator edits Vct A/B 3D and computes dot, cross, norm, angle; Unit Converter has 12 categories/118 units with affine temperatures | Vector matrix/list expressions remain separate from scalar evaluator |

## 4. Shared C++ modules and commands

New pure C++17 modules under `components/calculator/` (registered in CMake and built for both
host and ESP32-P4):

- `base_n.hpp/.cpp` — 32-bit base-N evaluator/formatters.
- `units.hpp/.cpp` — 12 categories / 118 units, affine temperature conversion, aliases.
- `number_theory.hpp/.cpp` — deterministic 64-bit Miller-Rabin, Pollard-Rho/Brent factorization.
- `complex_calc.hpp/.cpp` — complex expression evaluator/formatters (rect/polar).
- `polynomial.hpp/.cpp` — 1–8 linear systems, 1–8 degree polynomial roots, polynomial inequalities + interval formatting.
- `distributions.hpp/.cpp` — 8 statistical distributions (PDF/PMF, CDF, inverse).
- `stats_extra.hpp/.cpp` — two-variable summaries, correlation, 11 regression models (including cubic/quartic/med-med/sinusoidal/logistic/exponential-base).
- `finance.hpp/.cpp` — simple/compound interest, NPV/IRR, amortization, rate conversion, cost/sell/margin, dates, depreciation, bond price.
- `database_data.hpp/.cpp` — 118 elements + 35 CODATA constants.
- `pylite.hpp/.cpp` — bounded Python-subset interpreter with draw/turtle command stream.
- `conic.hpp/.cpp` — analytic Graph Solve reports + markers for circle/ellipse/parabola/hyperbola.
- `geometry.hpp/.cpp` — bounded dynamic-geometry scene (16 shapes), primitives/constructions/
  transforms/measurements/hit-test/labels/expression/slider/animation/background, deterministic GEO4 serialization in session v19.
- `fast_stream.hpp` — lightweight output/input stream helper replacing libstdc++ iostream formatting.

Host/developer commands added (all return in JSON `command_status`; `manifest`/JSON exposes state):

```text
basen <expr> [base]                 Base-N evaluate (e.g. basen FF+1 16)
convert <value> <category> <from> <to>   Unit converter (e.g. convert 25.4 Length cm in)
factor <expr> / factor current      Prime factorization
dist <kind 0..7> <a> <b> <c> <x>    Distribution compute
ineq <degree> <relation> c0..cn     Polynomial inequality solve
poly <c_n..c0> / poly3 a b c d      Polynomial roots
simul <n> <augmented rows...>       Linear system
simul2 a b c d e f                  2x2 linear system
finance <mode 0..8> p0 p1 p2 p3     Financial calculation
date diff Y1 M1 D1 Y2 M2 D2         Date difference
sheet set A1 5 / sheet get A2 / sheet select B1 / sheet demo / sheet clear / sheet new NAME
sheet format A1 fill=yellow fg=blue align=right num=fixed2 / sheet format next|align|number|reset
sheet csv export [comma|semicolon] / sheet csv save NAME / sheet csv load NAME
sheet csv import <escaped rows> / sheet copy|cut|paste / sheet fill A1:B3 <formula>
sheet sequence A1:A5 <start> <step> / sheet saveas NAME / sheet open NAME / sheet delete NAME
sheet recalc / sheet insertrow|deleterow <1..999> / sheet insertcol|deletecol <A..Z|1..26>
sheet sort A1:A5 ASC|DESC / sheet show formula|value|toggle / sheet store A1 D / sheet recall D B1 / sheet grab A1
sheet range A1:B3 / sheet select A1:B3 / sheet copy [A1:B3] / sheet cut [A1:B3] / sheet paste (block at current cell)
sheet edit box: OK on cell, type formula/value, OK commits + moves down; formulas include CellIf(cond,true,false)
cell formulas: SUM/AVERAGE/MIN/MAX/COUNT + CellSum/CellMean/CellMedian/CellMin/CellMax/CellCount/CellProd (case-insensitive)
memory / memory storage / memory main / memory vars / memory backup / memory restore [BACKUP.G4M]
memory save NAME KIND <escaped text> / memory savehex NAME KIND <hex> / memory appendhex NAME <hex> / memory cat NAME / memory load NAME / memory delete NAME
memory mkdir NAME / memory rename OLD NEW / memory list
conic solve / geom reset|clear|template N / geom point|segment|line|ray|vector|circle|polygon|regularpolygon
geom select N / geom midpoint / geom perpbisector / geom parallel|perpendicular X Y / geom intersection A B
geom translate DX DY / geom reflect x|y|o / geom rotate DEG [CX CY] / geom dilate K [CX CY] / geom delete|measure
geom cursor X Y / geom click [add] / geom movevertex N X Y / geom label TEXT / geom hide|show / geom style <name|next>
geom lock|unlock / geom undo|redo / geom drag X1 Y1 X2 Y2
geom expr TEXT / geom slider <min> <max> <value> [step] / geom slider on|off|set V|step V|move N
geom stroke X1 Y1 X2 Y2 ... [up to 16 points] / geom bezier X0 Y0 X1 Y1 X2 Y2 X3 Y3
geom animate DX DY STEPS / geom anim tick [n] / geom anim stop / geom anim pause|resume / geom anim loop on|off / geom anim speed 1..8 / geom anim seek F|step D
geom track add <obj 1..16> <steps> <dx> <dy> / geom track key <slot 1..4> <frame 0..64> <dx> <dy>
geom track easing <slot> linear|in|out|inout|step / geom track table [slot]
geom track select <slot> / geom track remove <slot> / geom track clear
geom bg grid|off|image|imagegrid|clear / geom bg tone light|medium|dark / geom bg import NAME
geom bg crop X0 Y0 X1 Y1 / geom bg crop reset / geom bg rotate 0|90|180|270
geom bg flip h|v|both|reset / geom bg transform reset
geom bg angle DEG|reset / geom bg scale X [Y]|reset / geom bg shear SHX [SHY]|reset / geom bg pan PX [PY]|reset
graph3d <expr> / graph3d template <0..5|name> / graph3d view iso|front|top|side
graph3d orbit YAW PITCH / graph3d auto on|off / graph3d tick / graph3d section z|x|y <value>|off
graph3d style wire|shade|both / graph3d intersect fn <expression in x,y>
graph3d light studio|headlight|directional|ambient|rim / graph3d shadow on|off / graph3d selfshadow on|off
graph3d texture none|checker|stripes|bands|rings / graph3d alpha 10..100 / graph3d transparent on|off
graph3d intersect imp <expression in x,y,z>
graph3d trace X Y|off / graph3d intersect <surfaceA 0..5> <surfaceB 0..5>
dyna play|stop|tick [n]|loop on|off|speed 1..4 / finance solvefor <field 0..3> <target> / finance table [page]
finance bond memo [face coupon yield years] / finance coupon days <ppy> / probsim seed <n> / probsim refresh <1..10>
probsim bias <0..1> / probsim outcomes <n> / probsim tick [chunks]
list add|set <1..26> ... / list clear <1..26> / list select <1..26> / list get <1..26> <row>
list seq <1..26> <count 1..999> <start> <step> / stats row <first row 1..999>
list sort <1..26> ASC|DESC / list delete <1..26> <row>
list copy|transfer <src 1..26> <dst 1..26> / list move <src> <dst> / list swap <a> <b>
stats tab <0..3> / stats file <1..6> / stats subname <list 1..26> <text> / stats color <list 1..26> <color|0..9>
stats xlist <1..26> / stats ylist <1..26>
stats graph <0..8|name|next> / stats gsetup <1..3> [type 0..8|9 keep] / stats 2var <0..10> / stats savefunc [slot 1..4] / stats residual <list 2..26>
ztest <mu0> / ttest <mu0> / cint <conf%> / tint <conf%>
ztest2 [mu0] / ttest2 [mu0] / ftest / zprop X1 N1 X2 N2 / chigof / chi2way R C rows... / anova1 [k] / anova2 A B R / linttest
gfunc <slot 1..20> <expr> / gfunc type <slot> <0..11|name> / gfunc show <slot> <0|1> / gfunc clear <slot>
graph select <slot> / graph view / graph type <name|index> / graph modify <A..Z> <value>
graph solve root|max|min|intersect [slot]|integral [a b]|yint|xcal <y>
graph sketch clear|point|line|circle|vline|hline|text|tangent|normal ...
graph split on|off / graph ineq union|intersection / table store <slot> <list 2..26>
vector set a x y z / vector set b x y z / vector dot|cross|norm|angle
python reset|new / python script <text> / python run / python save NAME / python open NAME
python delete NAME / python var get A
rec <type> a p q b / rec graph [points|joined|web|phase] / rec mode points|joined|web|phase
rec sum on|off / rec values [n] / rec table / rec sequence
probsim <type 0..5> <trials> / econ <mode> <samples> / database <symbol-or-name>
db const <index> / db store element A / db store const B
db search|filter <query> / db search clear / db next [±1]
db weight <value>|reset / db const set <value>|reset
db pin / db unpin / db drawer|mydrawer / db open <slot 1..12>
db export elements|constants [sheet]
wizard / getstarted / help / converter / format menu / result auto|decimal|mixed|improper|dms|eng|reng
complexmode real|rect|polar / apps page next
```

Session schema v19 (`components/ui/session.cpp`) persists settings (format view/key, option numbers,
complex mode, language/country, brightness/power/battery preferences, wizard completion), bounded
app state (equations/statistics setup, sparse 999×26 sheet cells with coordinates/raw/style and
formula-view, Conic parameters/solve report, recursion parameters/table/graph mode/sum, geometry
scene + cursor + labels/expressions + slider + multi-track keyframe timeline state (paused/loop/speed/frame, up to 4 tracks x 3 keys with per-track easing and keyframe table) + background mode/tone/pixels/name + background normalized crop/rotation/flip transform plus arbitrary angle (-360..360), independent X/Y scale (0.125..8), shear (-1..1), pan (-1..1) and bilinear resampling state,
database/finance/probability/E-CON5/exam mode, Dyna expression, 3D expression/template/view/
section/trace/auto/style/light/shadow/self-shadow/texture/opacity/intersection-curve state, Dyna coefficients/range/auto/loop/speed, Financial params/solve-for/target/table state, Probability Sim params/seed/refresh/PRNG state, Python script, vector result), statistics list
files (all 6 list files compactly encoded as **L3 base64** or shorter **L2** text snapshots with **26 lists each**, 26 sub-names/colours per file, active file/list,
X/Y list selection, Graph1–3 setups), and the bounded virtual storage files (names/kinds/content),
alongside v1 history/variables/functions/viewport/keymap. Version 1–18 payloads still restore with
new fields initialised to defaults (v3/v4 dense 12×8 sheet records map into the sparse model;
v17 sessions default 3D self-shadow to off and v18 sessions default per-track easing to linear; older 6-list statistics snapshots map into Lists 1–6 with Lists 7–26 empty; old GEO1/GEO2 scenes
map into GEO4 (GEO1/GEO2 without expression); the session envelope stays bounded by the 32,768-byte storage
limit.

## 5. Rendering and performance

- `render_overhauled()` (`components/ui/ui_render.cpp`) draws the full logical frame; modal
  overlays render the background scene first, then checkerboard scrim + popup.
- `show_option_numbers_` setting, format view, complex mode, battery simulation and modal state
  are part of `Runtime::render` header/visual invalidation; Home chrome changes force a full frame
  while Home-only edits keep the bounded partial region (`0,80,854,374`). Incremental output is
  byte-identical to independent full rendering at 800×480, 1024×600, 1280×720.
- New app drawings use bounded loops and fixed buffers; no heap allocation in render paths.
- Host build `Application` size is 154,888 bytes (measured in JSON `application_object_bytes`; includes Database search/category/series/zoom/override/drawer state, bounded table custom-row vector and sheet auto-recalc/cursor-move flags plus heap formula cache, Geometry crop/transform/angle/XY-scale/shear/pan + 4x3 keyframe tracks with per-track easing, 3D Graph texture/opacity/self-shadow state, the 42-cell Equation coefficient grid, solver bounds/guess and 20-slot Graph domain/parameter-sweep/style/color/link/active-window arrays),
  20,376 bytes smaller than pass 9 after fixed spreadsheet arrays were replaced by a heap-backed
  row-major sorted vector (plus the retained 128-cell clipboard): 76,832 bytes graph samples,
  six fixed geometry undo/redo snapshots (~26 KiB), 26-list per-file metadata (~2.4 KiB), up to
  2,048 statistics values on the heap (16 KiB max), spreadsheet cells on the heap (4,096-cell /
  16 KiB text budget; ≤~164 KiB cell records + text), geometry background/slider/animation state
  (~4 KiB), and 3D style/intersection-curve state (~3 KiB).
  ESP32-P4 rev3 build compiles under `-fno-exceptions` (new modules guard their try/catch paths)
  and links to the size recorded in the verification section below (bootloader
  unchanged; ESP-IDF profile builds with `CONFIG_COMPILER_OPTIMIZATION_SIZE=y` for the
  2 MiB factory app partition in `partitions.csv`). Replacing `<sstream>/<iomanip>/std::quoted` formatting in the
  calculator/UI/session paths with the lightweight `pc/fast_stream.hpp` stream helper removed the
  linked libstdc++ iostream/locale/facet dependency and reclaimed ~140 KiB of flash.

## 6. Earlier verification records

- `python firmware/tools/build_host.py` → **PASS 2155 assertions** (original 1600 + new
  module/UI/keymap/Distribution/Graph-template/Equation-flow/Graph-domain/list/Graph-style/link/Graph-preset/active-window/Database-category/zoom/table-row/Spreadsheet-settings+format/Database-prose+series/session-v20 assertions), native host only, no hardware results. The `--sanitize` (UBSan) build also passes 2155 assertions.
- `python firmware/tools/build_idf.py rev3` → **PASS** (ESP32-P4 image built, not flashed;
  binary **1,053,872 bytes / `0x1014b0`**, 1,039,952 bytes free (~49.6%) in the 2 MiB factory
  partition; SHA-256
  `9b410dc456bb5ed42cdb67b20c659e0c9783fa002a919a490a1b6ea7a0edcf65`; hardware tests false).
  `CONFIG_COMPILER_OPTIMIZATION_SIZE=y`, compact in-house helpers, the `pc/fast_stream.hpp`
  replacement of iostream formatting and the pass-28 direct-append JSON builder keep the expanded
  feature set compact; pass-31/32 growth took the image past the old IDF-default 1 MiB factory
  partition, which was enlarged to 2 MiB in `partitions.csv` (16 MB flash, nvs/phy_init offsets
  unchanged) as tracked in `memory-profile.md`.
- Pass-27 CG100 Equation/Graph pass: Equation now has a Type→Unknowns/Degree/Setup→Editor→Result
  flow with 2–6-unknown coefficient grid, degree 2–6 polynomial editor, quadratic discriminant,
  repeated-root `(MULT n)` grouping, and a Newton Solver with selected-variable source equations and
  Lft/Rgt residual warnings; Graph accepts domain suffixes `expr,[xmin,xmax]`, parameter sweep
  suffixes `expr,[A=v1,v2,v3]` (up to four variants), `graph plist <slot> <var> <list 1..26>`, and
  Table list domains via `table list <1..26>` / `table range`, with deterministic render tests.
  Session remains v19 (eq_tab accepts 0..3). Pass 28 compacted `Application::json()` from repeated
  `std::string` concatenation/temporary formatting into direct append helpers (`jkey`/`jesc`/`jnum`/
  `jbool`/`jdbl`), reclaiming >30 KiB; it then restored adjustable Solver bounds/initial guess,
  added exact small-integer quadratic rational/radical display, Graph line styles/color menu and
  Graph-Link crosshair/table-row highlight, and Database element-category filtering while raising
  free flash to 18,832 bytes. Pass 29 added seven Graph built-in presets (line/quadratic/vertex/
  cubic/sin/cos/tan) with Tools entries, split-view active-window switching with border/hint/key
  routing, Equation variable auto-detection (`eq var auto`) and extended quadratic exact display
  (linear fallback, complex radicals, coefficient bound ±10000), and Database category blurbs plus
  a periodic element zoom card. Pass 30 added Graph/Table custom and list-domain row add/insert/delete/edit with Tools entries, Spreadsheet auto-recalculation/manual cache/cursor-move settings and selection-wide batch format cycles, and Database per-element prose plus series highlight; shared range parsing/category tables, case-insensitive token helpers, on/off and token parsers plus heap-vector table rows reclaimed flash while adding those features, leaving the image **1,038,768 bytes** with **9,808 bytes free** (1,344 bytes smaller than pass 29).
- Pass-32 session v20 + Fusion legend redesign: the session format was bumped to v20 (trailing
  block after the v19 easings) persisting `graph_tab`, the 16 extra Graph slots, all 20 slots'
  type/style/color/domain/parameter-sweep state, split/inequality/Graph-Link/active-window,
  Sketch overlays, `graph_solve_result`, Table list/spec/custom rows, Spreadsheet
  auto-recalc/cursor-move flags, Database `db_category`/`db_series` and Catalog view/history/pins —
  bounds-validated on restore, with v1–v19 payloads still restoring (legacy fixtures strip tokens
  until the older version parses; see `firmware/tests/phase32_tests.cpp`). A UBSan-found
  out-of-bounds write in the quartic regression fit (`stats_extra.cpp` power-sum loop) was fixed
  with the correct loop bound and a 0..4 degree guard. The Fusion keypad and case were then
  rebuilt to match the CG100 hardware — same two legend sketches and two extrusion features,
  no new timeline features: primaries/digits/math in **Segoe UI Semibold** (the humanist sans
  closest to the CG100 keycap print), tool/d-pad keys as **Font Awesome 6 Free Solid** icons
  (HOME house, gear, back arrow, VARIABLE √x, TOOLS ellipsis, TAB◀/TAB▶ angles, PAGE
  arrow-longs, OK check, DEL, CATALOG bars), with Lucida Sans Unicode retained only where
  Segoe lacks glyphs (`eˣ`, `×10ˣ`, `−`, `log□`, `°′″`, `▣`, `␣`, and the fraction key's
  stacked-rectangle glyph) and the single `∠` alternate in Segoe UI Symbol. The lower numeric
  block primaries were enlarged for legibility and the EXE key carries the word `EXE` rather
  than a play icon. Case colours sampled from the CG100 hardware photo: the chassis (sleeve,
  camera/USB-C caps, display surround) is carbon black (RGB 23,25,27), default keycaps are
  white (RGB 242,242,240) with black primary legends (`Keypad legend ink`, 78 bodies),
  navigation/function specials (SW1–7, SW10–12 and the d-pad directionals) are light grey
  (RGB 198,202,205) with a mid-grey OK centre (RGB 172,177,182), and the side wake pill is
  light grey. Following the CG100, all 58 alternate texts (56 SHIFT/ALPHA alternates plus the
  `SHIFT`/`ALPHA` words above SW08/SW09) are printed on the case in the gaps above their keys
  at a uniform 0.14 cm height — not on the keycaps — coloured per-body SHIFT turquoise
  (78 bodies, RGB 117,234,180) / ALPHA orange (38 bodies, RGB 219,129,44), with the SW08
  SHIFT keycap itself turquoise with a dark up-arrow and the SW09 ALPHA keycap blank orange.
  A final tidy removed the legacy unused digit-artwork sketch (keypad sketches 3 → 2) and the
  superseded legend/keycap appearances; the document was saved in Fusion (keypad timeline
  stays at the same two legend extrudes) and all 49 keycap placements were verified exact
  after a full Fusion restart/reopen. The rev3 image grew to **1,053,872 bytes**, past the IDF-default 1 MiB factory
  partition, which was therefore enlarged to 2 MiB via `partitions.csv` (1,039,952 bytes free).
  `firmware/model3d/popcalc.glb` remains the previous external Fusion/Blender export, so the
  legends and colours baked into the web preview model lag this redesign until that pipeline is re-run.
- Flash reclamation: replacing two incidental long double computations (exact-sqrt integer seed in
  expression.cpp, PyLite range sum in pylite.cpp) with double removed quad-precision soft-float/sqrtl
  helpers (~16,896 bytes reclaimed), leaving the pass-15 image 3,984 bytes smaller than pass 14
  despite the Database additions.
- Pass-17 flash reclamation: firmware-only throw stubs replace libstdc++ exception class/typeinfo/throw
  helpers with abort stubs (7,024 bytes measured) and a Lanczos log-gamma helper replaces std::lgamma,
  removing the standalone libm lgamma helper (~3.7 KiB); the pass-17 image is 7,760 bytes smaller than
  pass 16 despite the new Geometry angle/scale controls.
- Pass-19 flash reclamation: compact in-house expm1/log1p/erfc and hyperbolic/complex-trig helpers replace
  ~7.5 KiB of libm functions; the pass-19 image is 2,864 bytes smaller than pass 18 despite the new
  independent X/Y scale, shear and pan controls, restoring 16,848 bytes free in the 1 MiB partition.
- Pass-20 flash reclamation: compact in-house fmod/remainder/hypot/round helpers replace their libm
  counterparts while 8-bit/16-bit and Adam7 PNG decoding are added; the image is 880 bytes smaller than
  pass 19 despite the new PNG support, raising free space to 17,728 bytes.
- Pass-21 headroom preservation: 3D procedural textures and alpha blending add bounded quad-shading and
  span-blend code; the image keeps 14,528 bytes free in the unchanged 1 MiB partition.
- Pass-22 reclamation and low-bit PNG: compact in-house pow/asin/acos/log10 helpers replace libm
  pow/acos/asin/log10 (~5.5 KiB reclaimed before adding PNG support); the image is 5,312 bytes smaller
  than pass 21 while adding 1/2/4-bit gray/indexed PNG decoding (Adam7 included), raising free space to
  19,840 bytes (~1.9%) in the unchanged 1 MiB partition.
- Pass-23 reclamation and ray-marched self-shadowing: in-house `parse_double_calc` and
  `trunc/floor/ceil/round_calc` helpers plus manual FastIn decimal/integer parsing replace libm
  `strtod`/`strtol`/`strtoll` and direct floor/ceil/trunc/round calls; the pre-feature reclamation
  image was 64 bytes smaller than pass 22, and the final image with self-shadowing is 752 bytes
  smaller than pass 22, raising free space to 20,592 bytes (~2.0%) in the unchanged 1 MiB partition.
- Pass-24 geometry easing/keyframe tables: per-track easing interpolation, on-canvas selected-track
  keyframe table row, `geom track easing`/`geom track table` commands/tools, JSON easing/keyframes and
  session v19 persistence with v18 linear default; the image grows 3,168 bytes versus pass 23 and keeps
  17,424 bytes (~1.7%) free in the unchanged 1 MiB partition.
- Pass-25 CG100 keypad layout and physical legends: all 49 switch identities/positions are retained;
  the keypad ON/OFF functions are omitted because the side button owns wake/sleep. Top row is
  HOME/TAB◀/TAB▶/▲/[gap]/PAGEUP; every other CG100 key uses its printed SHIFT/ALPHA alternate
  (all 26 A-Z letters appear once), including new `:TABPREV`/`:TABNEXT`, `:PAGEUP`/`:PAGEDOWN`,
  `:VARIABLE`, `:CATALOG`, `:TOOLS`, `:MIXED`, `:CONVERT`, `:ANGLE`, `:DMS`, `:SELECT`, `:COPY`,
  `:CAPTURE`, `:INSERT`, `:APPROX`, `root(`, `logb(`, `theta`, and complex `i` actions. Fusion
  keypad occurrences/components are renamed to the final layout; original dark keycap appearances
  are retained and all keycap/faceplate legends are white using one Unicode-capable face
  (Lucida Sans Unicode) with consistent length-based sizing (pass 32 later split this into
  Segoe UI Semibold + Font Awesome icons — see the pass-32 bullet above). The legends are built as two optimized
  sketches + two extrusion features (`CG100 keycap legend paint`, `CG100 alternate legend paint`)
  in the `Keypad - CG100 legends` timeline group placed immediately after
  `Keypad - native rounded caps and corrected flat legends`.
  `firmware/model3d/popcalc.glb` carries the same 105 white labels (49 primary primitives on key
  nodes + 56 alt labels in one static `cg100_alt_legends` node). Host PASS 2,030 assertions; rev3 image 1,033,520 bytes (`0xfc530`),
  15,056 bytes free in the unchanged 1 MiB partition; session remains v19.
- Manual screenshot QA contact sheet: `docs/firmware-ui-overhaul-contact-sheet.jpg` (100 states
  across Home, HOME pages, Settings, graph/table/function, mixed 20-slot Graph editor, mixed
  polar/parametric/inequality graph, Graph Solve + tangent sketch, split Table-with-Graph,
  equation/matrix/statistics, Statistics Box/Pie/NPP/Histogram graphs/Setup/ANOVA/coloured list
  files/List 26 page/X-Y Setup/scatter/List 2 999-value row scroll, distribution, spreadsheet/
  formatted cells/formula view/sparse Z999 scroll/multi-cell selection-paste/4082-cell 4096
  capacity scroll, Dyna auto-speed, Conic/Conic Solve/3D shaded sphere/cone/saddle,
  intersection curves, directional-light sphere with floor shadow and implicit z-section
  circle, cylinder section/contour trace/sphere relationship, recursion table/graph/web,
  inequality, Python editor/shell+file, Base-N, Financial amortization Table tab, Geometry
  template/construction/pointer-lock/drag-slider-expr/multi-track keyframes/Bezier+stroke+timeline+BMP/
  JPEG gradient background/crop-rotate-flip/arbitrary-angle-scale resampling background, independent XY scale/shear/pan background, measurement-box icon palette, 16-bit/Adam7 PNG background, 1/2/4-bit indexed PNG background, 3D textured/translucent sphere, 3D ray-marched self-shadow wavy surface, Geometry per-track easing and keyframe table, Database periodic table/constants/search-filter/edited weight/My Drawer/periodic-sheet export, Probability Sim seeded bias,
  E-CON5, Exam Mode, Vector, Converter, Get Started/wizard, Help, Format, History, Catalog,
  Camera, Photos, Memory Main/Storage).
- Low-bit PNG session v19 roundtrip preserves decoded background pixels and transforms; 3D self-shadow session v19 roundtrip and v17 default conversion tested; Geometry per-track easing session v19 roundtrip and v18 default-linear conversion tested; existing photo preview pixel tests, camera controls, battery/charging simulation and
  incremental-vs-reference framebuffer equivalence still pass.
- Loopback preview server verified at `http://127.0.0.1:8765` (HTTP 200, `page=home`,
  `application_object_bytes=154808`, `db_tab=0`, `db_z=1`, `db_search=""`, `db_category=""`, `db_zoom=0`, `graph_link=false`, `graph_style=0`, `graph_active_window=0`, `db_drawer_count=0`,
  `db_weight_count=0`, `db_const_count=0`, `geom_bg_crop=[0,0,1,1]`, `geom_bg_rot=0`, `geom_bg_angle=0`, `geom_bg_scale=1`, `geom_bg_scale_x=1`, `geom_bg_scale_y=1`, `geom_bg_shear_x=0`, `geom_bg_shear_y=0`, `geom_bg_pan_x=0`, `geom_bg_pan_y=0`, `geom_track_count=0`, `geom_track_easing=[]`, `geom_keyframes=[]`, `geom_measure_icons=18`, `geom_measure_icon_mask=1`,
  `geom_track_sel=0`, `dyna_speed=1`, `dyna_loop=true`, `prob_seed=305419896`,
  `prob_refresh=1`, `sheet_max_cells=4096`, `sheet_clip_max_cells=128`,
  `sheet_session_bytes=7`, `stats_list_max=999`, `stats_total_values=0`,
  `stats_total_value_budget=2048`, `stats_row=0`, `stats_list_count=26`, `graph3d_style=0`,
  `graph3d_light=0`, `graph3d_shadow=true`, `graph3d_self_shadow=false`, `graph3d_texture=0`, `graph3d_alpha=100`, `graph3d_curve_count=0`, `sheet_rows=999`,
  `sheet_cols=26`, `sheet_text_budget=16384`, `sheet_text_used=0`, `geom_anim_paused=false`,
  `geom_anim_loop=false`, `geom_anim_speed=1`, `physical_testing=false`); no device flashing
  or hardware qualification is claimed.
- No device flashing, hardware measurement, or physical qualification is claimed.
