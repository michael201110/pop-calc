# CG100 feature-gap audit (post-overhaul pass 32)

Research reference: [`../../docs/cg100-research/features.md`](../../docs/cg100-research/features.md).
This audit maps every CG100 area to what the pop!calc firmware now provides, distinguishing
fully implemented bounded subsets from remaining gaps. No physical hardware qualification is
claimed; camera, charging, battery, E-CON5 and host preview stay explicitly simulated or
unavailable where the hardware is not present.

## Status legend

- **Implemented** — usable in the firmware UI and/or command surface and covered by host tests.
- **Partial** — useful bounded implementation with documented limits.
- **Simulated/boundary** — intentionally honest placeholder because the hardware/transport is absent.

## Application-by-application audit

| CG100 area | pop!calc status | Implemented in this firmware | Remaining gap / honest limit |
| --- | --- | --- | --- |
| Calculate (4.1) | **Implemented (bounded)** | Natural entry, exact/approx, history browse/reuse, FORMAT toggle/menu, complex fallback, prime factor, converter, vector, tools, undo/redo, 26 variables | No full CAS/arbitrary precision; no 30-line editable history list with downstream re-evaluation; complex mode formatting is bounded |
| Statistics (4.2) | **Partial (much closer)** | **26 lists per file**, each up to **999 values** (List 1 and Lists 2-26 now share 999 per-list capacity; **2,048-value global budget** shared across all 6 files), across **6 switchable list files**; 6-column pages and **scrolling 8-row list view** with real row numbers (`stats row`, UP/DOWN); LEFT/RIGHT list selection; **list copy/transfer/move/swap** at 999 values; `list seq` sequence fill; per-list sub-names/colours for all 26 lists; sort/delete/get/clear for Lists 1-26; configurable **X List / Y List** driving 2-var regression, save-function, residuals and scatter/XY-line graphs; 1-var/2-var summary, **9 graph types** (box, histogram, broken line, pie, bar, normal probability, normal density, scatter, xy line), **independent Graph1-3 setups** with keep-type sentinel, **11 regression models** (linear, quadratic, log, exp, power, cubic, quartic, med-med, sinusoidal, logistic, exponential base), Z/t/F tests, 2-proportion Z, chi-square GOF/two-way, one-way ANOVA, **two-way ANOVA with replication**, linear-regression t, Z/t confidence intervals, **save regression function / residuals in list (2-26)**, Tools commands; `statistics()` supports up to 999 values; **compact L3 base64 session list encoding** (with shorter-L2 fallback and L2/legacy-5-list read compatibility); all 26-list files, metadata, X/Y selection and graph setups persisted in session v19 | All six files share a **2,048-value global budget** (vs 26x999x6 dense capacity) so Application heap use and the 32,768-byte session envelope stay bounded; no batch multi-list operations UI beyond commands, custom graph styling/outlier options, test graphs/result-save-in-list, sinusoidal/logistic initial-guess controls, or all Casio error guard rails |
| Distribution (4.3) | **Implemented (bounded)** | 8 distributions, Select/Setup/Results tabs, PDF/PMF/CDF/inverse, shaded-tail curve, parameter bounds; **save probabilities to any List 1–26** via Distribution Tools or `dist store <list> <start> <step> <count 1..200>` (uses the bounded 999/list + 2,048-value statistics budget); Tools commands | Setup supports scalar and List 1-26 inputs, inclusive tails, inverse CDF and common-upper-bound intervals. Seven rows are computed per view. List editing remains in Statistics. The store command uses a regular PDF/PMF grid. Extreme upper tails can lose precision through CDF subtraction. |
| Spreadsheet (4.4) | **Partial (much closer)** | **Sparse A1:Z999 grid** (999×26 addressable, **heap-backed row-major sorted vector** with binary-search lookup, **4096 populated-cell cap** and **16 KiB raw cell-text budget**, 128-byte cell cap) with scrolling 8×8 viewport; direct OK edit box; formulas/`$` absolute refs, `SUM/AVERAGE/MIN/MAX/COUNT` + `CellSum/CellMean/CellMedian/CellMin/CellMax/CellCount/CellProd`, `CellIf`; insert/delete row/column; range sort; **multi-cell range selection and 128-cell rectangular copy/cut/paste** with formula translation and style copy; formula/value toggle; store/recall/grab; CSV export/import/save/load; native `.SHEET` v2 (v1 read); fill/sequence; per-cell fill/char colour/alignment/number format; **auto-recalculation toggle** (`sheet autorecalc|auto recalc on|off|toggle`), **manual recalc cache** (`sheet recalc`, header `MANUAL`), **cursor-move-after-edit setting** (`sheet cursormove|cursor move on|off|toggle`, header `NOADV`), **selection-wide batch formatting** (`sheet format [A1:B2|current] fill/fg/align/num`, selection-wide fill/align/number/reset cycles); Statistics tab; **compact S4 varint+base64 session payload in SESSION 9** (v5–v8 inline records still restore) with `sheet_session_bytes` JSON estimate; Tools/commands | Heap vector is bounded to 4096 populated cells / 16 KiB text and clipboard stays 128 cells; full dense 999×26/25,974-cell storage is not represented, and the 32,768-byte session envelope limits how many large cells persist at once (typical 2028-cell sheet fits within envelope; oversized full sheets are visibly refused by the session guard). Auto-recalc and cursor-move settings are RAM-only (not session-persisted); no full colour picker UI beyond Tools/commands, named ranges or insert-cell dialog |
| Graph & Table (4.5) | **Partial (much closer)** | **20-slot mixed editor** with types `Y=`, `r=`, `X=`, Parametric pair, `Y<`, `Y>`, `Y<=`, `Y>=`, `X<`, `X>`, `X<=`, `X>=`; scrollable function list and type editing; coloured/visibility controls; **line styles** Solid/Dash/Dot/Thick and 8-name **line color** palette per slot via `graph style`/`graph color` and Tools; **Graph-Link** crosshair (`graph link on|off`) linking the active Table cursor row to the selected graph in split view with row highlight; **split active-window switching** (`graph active graph|table`, Tools; active panel border, table-key vs graph-pan arrow routing); **7 built-in function presets** (`graph preset line|quadratic|vertex|cubic|sin|cos|tan <slot> ...` and Tools: y=Ax+B, y=Ax^2+Bx+C, y=A(x-B)^2+C, y=Ax^3+Bx^2+Cx+D, y=Asin(Bx+C), y=Acos(Bx+C), y=Atan(Bx+C)); **domain-restricted input** via `expr,[xmin,xmax]`, **parameter sweeps** via `expr,[A=v1,v2,v3]` (up to four variants) and `graph plist <slot> <var> <list 1..26>` (first four list values), **Table list domain** via `table list <1..26>` / `table range` (table Store-to-List follows the list domain), **custom materialized table rows** (up to 64) via `table row add <x>`, `table row insert <row> <x>`, `table row delete <row>`, `table row edit <row> <x>`, `table delete` and `table range` reset, with Tools entries (list-domain row operations edit the linked statistics list under its 999/2,048-value budget); parameter-sweep Tools entry; **linear-equation templates** (`graph template linear <a> <b> <c>` for ax+by+c=0 and `graph template point <x1> <y1> <m>` for point-slope, also in Graph Tools); **Graph Solve** (roots, min, max, intersection, integral, y-intercept, x-cal); **Modify coefficient** A-Z; **Sketch** overlay (clear/point/line/circle/vertical/horizontal/text/tangent/normal); **split Table-with-Graph**; table column Store-to-List; inequality fill with **Union/Intersection** hatched regions; viewport pan/zoom, trace and grid | Async/cache sampling covers slots 1-4; slots 5-20 and mixed types render synchronously; presets cover the seven listed built-in families (no free-form template editor or parameter-sweep presets), table row operations are command/Tools-driven and custom table rows persist in session v20 (list-domain rows follow the linked statistics list), no 3D-style fade/background/sketch editing UI; X-inequality intersection with Y-inequality is approximate; domain restrictions use the expression suffix (clear via slot clear), sweeps cap at four values, and Table domain switching is command-driven in this build; graph style/color/link/active-window/sketch state persists in session v20 |
| Dyna Graph (4.6) | **Improved** | Function/Setup/Graph tabs, A/B/C coefficient variables, start/end/step/current, **auto play/stop**, **loop on/off**, **speed x1..x4**, **coefficient stepping tick** (`dyna play|stop|tick|loop|speed`), Setup rows for auto/loop/speed, graph pan/zoom/reset, on-graph PLAY/STOP/LOOP/SPEED status; session v19 persists coefficients, range, var, auto/loop/speed | Auto-play advances on explicit tick/key events rather than a real-time host timer; single varied A/B/C coefficient track (no locus/envelope comparison or device timer) |
| Conic Graphs (4.7) | **Implemented (bounded)** | Setup/Graph/Solve tabs; circle, ellipse, parabola, hyperbola templates; Graph Solve report and orange markers for center/foci/vertices/axis/directrix/asymptotes/eccentricity/intercepts; pan/zoom/reset; command `conic solve` | No polar/parametric conic templates, Modify/trace/sketch tools; only the built-in four algebraic families |
| 3D Graph (4.8) | **Partial (much closer)** | Function/Graph tabs, z=f(x,y) with lowercase/uppercase X/Y, **sphere/cone/saddle/cylinder/plane templates**, clipped wireframe, **software shaded rendering** (depth-sorted triangles, two-sided diffuse + Blinn specular, 5 lighting presets Studio/Headlight/Directional/Ambient/Rim, projected floor drop shadows with toggle, **ray-marched heightfield self-shadowing** via `graph3d selfshadow on|off` with 12-step world-light ray march and 0.30 occlusion factor, default off, status `SS`, JSON `graph3d_self_shadow`, Tools entry, **5 procedural textures** None/Checker/Stripes/Bands/Rings via per-quad tint, **opacity 10..100%** with RGB565 framebuffer alpha blending and `graph3d transparent on|off`), Wire/Shaded/Shaded+Wire styles, view presets, orbit/auto-rotate, cross-section overlays/reports, trace, heightfield/function/implicit intersection curves and analytic pair reports, commands `graph3d ...`, session v19 persistence of style/light/shadow/self-shadow/texture/alpha/curves | Fixed single-projection floor shadow and bounded 12-step ray-marched heightfield self-shadowing only (no true light-space shadow maps, soft shadows, or self-shadowing on convex templates); procedural flat-shaded quad textures only (no UV-mapped bitmap/image textures, HDRI or bump maps); painter-order triangle alpha blending (no per-pixel depth peeling or order-independent transparency); bounded parameter/XY implicit contours (no general implicit-implicit 3D curve solver); auto-rotate is tick/key-driven, not a host timer |
| Recursion (4.9) | **Implemented (bounded)** | Sequence/Table/Graph tabs; arithmetic/geometric/linear/Fibonacci (Fibonacci sequence corrected); terms; sum-display toggle; table with cumulative sums; sequence points/joined graph, phase graph for Fibonacci, web/cobweb graph for first-term recurrences; commands `rec graph`, `rec mode`, `rec sum`, `rec values`; session persistence | Single sequence `a(n)` (no simultaneous u/v/w pairs), no circular-reference diagnostics, no explicit domain end cap 998/1e6, no sketch/trace/list-store UI |
| Equation (4.10) | **Partial (much closer)** | CG100-guided **Type → Unknowns/Degree/Setup → Editor → Result** tabs (Type keys/commands; 4-tab Simultaneous/Polynomial, 3-tab Solver); **Simultaneous 2–6 unknowns** with coefficient grid editor (`eq cell <row> <col> <value>`) and 6-name XYZWUV results; **Polynomial degree 2–6** coefficient editor via `eq degree <2..6>` / `eq cell 1 <col> <value>`, quadratic `DISC = ...` including `ERROR`, repeated-root grouping with `(MULT n)`, and **EXACT rational/radical quadratic display** (`EXACT: X1 = ...; X2 = ...` for integer-scaled coefficients up to ±10000, square-free radicand simplification, repeated-root singleton, linear fallback when leading coefficient is zero, and complex `a±bi` forms for negative discriminants); **Solver** Setup equation entry with `=` (single real root via Newton, selectable variable `eq var A..Z` or **auto-detected variable** `eq var auto` scanning single-letter unknowns, adjustable `eq bounds lo hi` and `eq guess value`, Lft/Rgt residual comparison and `WARNING: CONVERGENCE INSUFFICIENT`/`CONVERGED`, 10-digit root/residual output); keypad tab/entry/solve flow tested; quadratic, numerical root/derivative/integral/extremum, symbolic simplify/diff/integrate, polynomial/cubic and n×n linear system commands retained | Solver variable selection supports manual `eq var` or automatic scanning (`eq var auto`), but multi-variable systems still require manual choice; Solvers return one real root; exact display only covers integer-scaled quadratics up to ±10000 (linear fallback/complex forms included) rather than arbitrary symbolic/radical cubic/quartic forms; simultaneous singular-solution text is bounded to Gauss-Jordan messages; `eq coeff` grid and solver setup state are not persisted in session v19 |
| Num Ineq (4.11) | **Implemented (bounded)** | Setup/Result tabs; degree 1–4 (command up to 8), relation select, numeric roots/sign chart, interval text including `No Solution`/`All Real Values` formatting, command `ineq` | Numeric double endpoints; not exact √/π display form |
| Python (4.12) | **Partial** | Editor/Shell tabs, bounded PyLite interpreter (variables, loops, conditionals, functions, lists, strings, math, deterministic random, drawing/turtle) with returned draw-command stream rendered on the 192×384 canvas, storage file new/save/open/delete, 300-line/255-char/ASCII/8192-byte validation, calculator-variable import bridge (`python var get`) | Not MicroPython 1.9.4: no imports/classes/dicts/closures/exceptions; no autocomplete/character palette/jump/shell history heap semantics; no direct calculator list/matrix access |
| Base-N (4.13) | **Implemented (bounded)** | 32-bit arithmetic/logic with four-base results, FORMAT base cycle, grouped binary, signed/unsigned conventions, commands | No per-number base-prefix catalog UI (prefixes supported in parser), no app-specific Ans persistence across exit |
| Financial (4.14) | **Partial (much closer)** | 9 modes (Simple/Compound/Cash Flow/Amortization/Interest Conversion/Cost-Sell-Margin/Days/Depreciation/Bond), Financial/Setup/Graph/**Table** tabs; **Solve For + Target Result rows** with bounded numeric bracketing+bisection solver (`finance solvefor <field> <target>`), **paginated amortization schedule** (10 rows/page: period/payment/interest/principal/balance), **bond memo output** (price, coupon, coupon count, total/PV coupons, PV face, 182.5-day coupon period), `finance coupon days <ppy>`, balance preview, Tools entries; session v19 persists params/solve-for/target/table | Bounded numeric solver for continuous unknowns (discrete periods/day/year fields may have no bracket); no full variable solve-for on every discrete field, no 30/360 vs actual calendar coupon dates, no banking/rounding compliance |
| Geometry (4.15) | **Partial (rich bounded engine)** | Scene of 16 bounded shapes: point, segment, line, ray, vector, circle, polygon/regular polygon and **Stroke** (2-16 points, cubic Bezier sampling); pointer cursor/hit-select/freehand point add, pointer drag strokes/object dragging, vertex move editing (incl. strokes), 4-step undo / 2-step redo, static labels (<=16), live expression labels (x/y, slider S, A-Z vars, <=32), bounded on-canvas slider, **measurement box with 18-glyph vector icon palette** covering Coordinates, Distance/Length, Slope, Angle, Supplementary Angle, Radius, Circumference, Perimeter, Area, Equation, Vector components, Tangency, Congruence, Incidence, Rotation angle, Scale of dilation, Label/Text and Expression, with contextual active-mask highlighting, per-line measurement icons and word-wrapped rows (JSON `geom_measure_icons`/`geom_measure_icon_mask`), **multi-object keyframe animation timeline** (up to 4 object tracks x 3 keyframes, **per-track easing** Linear/Ease-In/Ease-Out/Ease-In-Out/Step via `geom track easing <slot> <mode>`, shared pause/resume, loop, speed 1-8, seek/step/tick, multi-lane progress and keyframe markers, on-canvas selected-track **keyframe table** row plus `geom track table [slot]` text output, JSON `geom_track_easing`/`geom_keyframes`; `geom track add|key|select|remove|clear`; single `geom animate` = 2-key track), **background image import for ASCII P2/P3, binary P5/P6 PGM/PPM, uncompressed 24/32-bit BMP, baseline JPEG and 1/2/4-bit gray/indexed plus 8-bit/16-bit PNG (gray/RGB/indexed/RGBA; indexed 8-bit; 1/2/4-bit MSB-packed samples; 16-bit high-byte sample; non-interlaced and Adam7-interlaced; stored/fixed/dynamic DEFLATE; inflate cap 40,000 bytes)** (<=64x64 downsample 32x32) with Grid/Off/Image/Image+Grid and tone, **bounded background crop/rotation/flip/arbitrary-angle/independent-scale/shear/pan transforms** (normalized crop x0/y0/x1/y1 0..1 with min span 1/32, quarter-turn rotations 0/90/180/270, arbitrary angle -360..360, independent X/Y scale 0.125..8, shear -1..1 with determinant >=0.25, normalized pan -1..1, H/V flips, resets; inverse-mapped bilinear resampling; JSON/label/render/session state), raw binary storage via `\xHH` plus `memory savehex`/`appendhex`; hide/show, palette colour/style, lock constraints; constructions/intersections/transforms; delete/measure; **GEO4** serialization in **session v19** (GEO1/GEO2/GEO3 still readable); Tools/commands | Measurement icons are a visual palette/active mask, not per-icon interactive constraint/lock/paste actions; JPEG limited to baseline (no progressive JPEG); PNG supports 1/2/4-bit gray/indexed plus 8/16-bit gray/RGB/RGBA across non-interlaced and Adam7 (no animated PNG); image transforms limited to normalized rectangular crop, quarter-turn/arbitrary-angle rotation, independent X/Y scale, bounded shear/pan and H/V flips with bilinear resampling (no perspective or bicubic resampling); tracks bounded to 4 objects x 3 keyframes with per-track easing (linear/in/out/in-out/step) and selected keyframe table (no arbitrary bezier easing or keyframe lists beyond 3 keys/track); bounded 16 shapes, 8 polygon vertices, 16 stroke points; images bounded to 6144-byte storage and 64x64 source |
| Database (4.16) | **Partial (much closer)** | 118-element periodic table with real 18-column layout/category tints/selection/details, 35 CODATA constants, store to variable; **three tabs** incl. **My Drawer**; **search/filter** (element symbol/name/category/Z, constant symbol/name/unit/value) with dimmed/selected matches and filtered `db next ±1`; **editable atomic weights and constant values** (up to 8 overrides each, CODATA originals shown, reset, honored by store/export); **My Drawer** pin/unpin/open up to 12 elements or constants; **spreadsheet export** (`db export elements` 595 cells -> PERIODIC, `db export constants` 144 cells -> CONSTANTS); Database Tools menu; **element category filter** (`db category next|prev|all|<category name>`) combining with search and `db next`, dimming nonmatches and selecting the first matching element; **per-element prose** (`db blurb`, element detail and zoom views: symbol/name/Z/category/period/f-block/mass plus category blurb), **series highlight** (`db series next|prev|all|clear|<category>`, orange borders on matching periodic cells, JSON `db_series`), and **periodic zoom card** (`db zoom on|off|toggle`, large symbol/mass/category/prose); session v20 persistence with validation (category filter and series highlight persisted in v20) | No element images; per-element prose is generated from element metadata/category rather than curated long descriptions; no custom element/data import or cell-format export |
| Prob Sim (4.17) | **Partial (much closer)** | 6 simulation types, trials 1-999, deterministic xorshift PRNG, setup/result tabs, bar chart, store counts to LIST 1, **per-type settings** (coin bias 0-1, dice faces 2-12, spinner segments 3-12, marble colors 2-8, random max 2-12), **PRNG seed** (reproducible runs), **refresh rate 1-10** with incremental `probsim tick`, Tools commands; session v19 persists params/seed/refresh/PRNG state | Card/marble models remain uniform buckets (no multi-column card draws, weighted marble mixes or refresh-driven real-time animation timer) |
| E-CON5 (4.18) | **Simulated/boundary** | Preparation/Analysis tabs, simulated time-based/cooling/pulse-style sampling and graph/statistics of generated samples, explicit “SIMULATED DATA / NO HARDWARE” label, command `econ` | No CMA CLAB transport, sensor library/calibration/setup memory/interval mode/real-time guidance/Ball Bounce/CSV exports; hardware transport is absent by design |
| Memory (4.19) | **Implemented (virtual file manager)** | Variables / Main Memory / Storage Memory tabs; live Main Memory group summary (variables, history, functions, lists, sheet, Python, storage, setup/exam); bounded storage files/folders (12 files, 10,000-byte budget, validated names), save/load/delete/rename/mkdir, BACKUP.G4M backup/restore of core state while preserving storage, file-kind dispatch to CSV/SHEET/PY/G4M, session v19 persistence | Virtual storage inside firmware/session rather than host/USB filesystem; no `.g4p/.bmp/.g3p` capture files, folder-level import/delete dialogs, USB `@MainMem` mirroring; backup covers bounded core state, not every CG100 group or photos |
| System (4.20) | **Partial / retained** | Diagnostics, battery/camera/photo status, capture format setting, brightness/power/Wizard/Get Started; retained pop!calc diagnostics | No full screen-capture-to-file counter (Capt01–20), context help, reset settings UI, USB connection mode selector or OS update flow |
| Exam Mode (4.21) | **Implemented (software policy)** | 5 modes, two-step confirm, coloured border/EXAM tag, app restrictions matrix, exam lock integration in Settings, session policy guard | Hardware witness/D50 qualification remains unqualified; no detailed per-mode timers/help page/username blanking/two-calculator unlock |
| Settings/Catalog/FORMAT/Wizard (6, 8) | **Implemented (bounded)** | 17-row two-column Settings, global format view/key/option numbers/complex/language/country/brightness/power/battery/wizard, grouped Catalog with ALPHA prefix search and option numbers, first-run five-step wizard, Get Started card, Help overlay | Settings show persisted values; host hardware brightness/translation not fabricated; no separate per-app Settings tabs or pinned Catalog history |
| File formats/interoperability (5) | **Partial** | Session v20 journal (reads v1-v19; v20 adds Graph tab, the 16 extra slots and full 20-slot type/style/color/domain/parameter state, split/inequality/Graph-Link/active-window, sketches and solve result, Table list/spec/custom rows, Spreadsheet auto-recalc/cursor-move, Database category/series and Catalog view/history/pins, with v1–v19 payloads default-converted; adds Geometry per-track easing values with v18 linear default conversion; retains 3D Graph ray-marched self-shadow flag with v17 default conversion, geometry procedural texture mode/opacity with v16 default conversion, Geometry independent X/Y scale/shear/pan resampling, 1/2/4-bit gray/indexed plus 8/16-bit Adam7 PNG backgrounds, 4x3 keyframe tracks, Database search/edited weights/constants/My Drawer, Dyna auto/loop/speed, Financial solve/table state, Prob Sim params/seed/refresh), virtual storage files with kinds CSV/SHEET/PY/G4M/TXT/DIR, CSV<->sheet, SHEET v2 sparse native format (v1 read), PY<->storage, G4M backup/restore, PPM/BMP/JPEG/1-2-4-bit gray-indexed and 8/16-bit PNG (Adam7-interlaced) geometry backgrounds, database/statistics/prob Sim store to lists/variables, Geometry GEO4 scene + per-track easing + 3D style/curve/self-shadow state + compact S4 sheet + 26-list L3/L2 statistics files in session v20 | No Casio .g4m/.g4p/.bmp/.g3p/.s4n/.s4t/.dat binary compatibility, no USB drive/@MainMem, no CSV list/matrix import outside Spreadsheet, no host filesystem path export |
| Camera / Photos / battery charging | **Retained pop!calc extras** | Full earlier behavior: camera request states, photo catalog/verify/delete/preview with pixel-compatible 752×288 preview geometry, battery/charging simulation | Physical sensor/photo storage qualification remains absent; no synthetic camera capture image |

## Feature-gap deltas closed in this pass

1. **Memory file manager** — Variables/Main Memory/Storage Memory tabs, virtual storage operations,
   backup/restore, file dispatch, session v19 persistence, CLI commands, tests.
2. **Spreadsheet** — CSV export/import/save/load, named sheet files, cell fill/char colour/alignment/
   number formatting, copy/cut/paste with relative and absolute formula translation, sequence/fill
   range, `$` references, case-insensitive `Cell*` functions, dynamic rendering of text marker and
   aligned numeric cells.
3. **Conic Graph Solve** — dedicated Solve tab, analytic properties and markers for all four conic
   families, error handling, command and UI entry.
4. **Recursion graphing** — Graph tab with sequence points/joined, Fibonacci phase graph, web/cobweb
   graph, sum display/column, mode commands and corrected Fibonacci semantics.
5. **Geometry tooling** — bounded construction engine with primitives, constructions, transforms,
   dynamic measurements, template scenes, TOOLS menu, commands and session persistence.
6. **Statistics depth** — two-sample Z/t, two-proportion Z, F test, chi-square GOF/two-way,
   one-way ANOVA, linear-regression t, Student-t confidence interval, tool entries and tests.
7. **Python file handling** — storage-backed new/save/open/delete, CG100 line/character limits,
   calculator-variable bridge and tool entries.
8. **Statistics depth pass 2** — 6 switchable list files and sub-names, nine 1-var/2-var graph types,
   cubic/quartic/med-med/sinusoidal/logistic/exponential-base regressions, two-way ANOVA, save
   regression function/residuals, extended Setup/Graph tabs and Tools entries.
9. **Graph & Table depth pass 2** — 20-slot mixed function editor and types, 12 inequality forms
   with union/intersection fills, Graph Solve (7 operations), Modify, Sketch overlay, split
   Table-with-Graph, table-to-list store, toolbar Tools entries and command coverage.
10. **Spreadsheet editing pass 3** — insert/delete row or column with style shifting, ascending/
    descending range sort, CellIf numeric and quoted-string branches, formula/value display toggle
    with header indicator, store cell→variable / recall variable→cell, cell-reference grab, Tools.
11. **Statistics persistence/data pass 3** — session persistence stores all six list files, per-file
    sub-names/colours and active file, independent Graph1–3 setups with keep-type sentinel, list
    sort/delete/get commands and coloured list headers.
12. **Geometry pointer/constraints pass 3** — pointer cursor + hit-test/click select/freehand point
    add, vertex move, 4-undo/2-redo snapshots, labels, hide/show, palette style, lock constraints
    refusing transforms/delete/vertex edits, GEO2 serialization with GEO1 compatibility, Tools.
13. **3D Graph cross-sections/relationships pass 3** — cylinder/plane templates, view presets,
    orbit/auto-rotate tick, z/x/y cross-section overlay and analytic reports/marching-squares
    contour, trace marker, surface relationship solver, clipped wireframe, lowercase `y` support,
    session persistence, Tools.
14. **Binary size reclamation** — replaced `<sstream>/<iomanip>/std::quoted` stream formatting with
    `pc/fast_stream.hpp`, removing linked libstdc++ iostream/locale/facet code (~143 KiB direct
    saving), then absorbed the new pass-3 features (~35 KiB) for a net 108,208-byte reduction at
    that checkpoint; after pass 4 (sparse spreadsheet/clipboard), pass 5 (26-list statistics),
    pass 6 (geometry interaction/background), pass 7 (3D shading/intersections), pass 8 (spreadsheet capacity), pass 9 (statistics 999-value lists), pass 10 (spreadsheet 4096-cell heap storage), pass 11 (geometry curves/timeline/binary images), pass 12 (3D lighting/shadows/implicit intersections), pass 13 (geometry JPEG/PNG decoding), pass 14 (Dyna/Financial/Prob Sim depth), pass 15 (Database depth plus removal of incidental long double uses), pass 16 (Geometry image transforms and multi-object keyframes), pass 17 (exception-stub/Lanczos-lgamma reclamation and Geometry arbitrary-angle/scale resampling), pass 18 (Geometry measurement-box icon suite), pass 19 (independent XY scale/shear/pan plus compact math-helper reclamation), pass 20 (16-bit/Adam7 PNG support plus fmod/remainder/hypot/round reclamation), pass 21 (3D procedural textures and transparency), pass 22 (1/2/4-bit gray/indexed PNG support plus pow/asin/acos/log10 reclamation), pass 23 (decimal/rounding parser reclamation plus ray-marched 3D self-shadowing) and pass 24 (Geometry per-track easing/keyframe tables), the final image remains 11,024 bytes smaller than the 1,042,176-byte checkpoint, within the unchanged 1 MiB factory partition with 17,424 bytes free.
15. **Spreadsheet sparse 999×26 grid & block clipboard pass 4** — sparse cell model (coordinates
    row/column/raw/style, 128-cell cap) with 8×8 scrolling viewport, range selection, rectangular
    copy/cut/paste up to 128 cells with formula translation and style copy, insert/delete row
    1–999/column A–Z shifting sparse coordinates, SHEET v2 native format with v1 compatibility,
    CSV import/export beyond 12×8, session v5+ sparse persistence with v1–v4 restore compatibility,
    updated Tools entries and tests.
16. **Statistics 26-lists-per-file pass 5** — expanded each list file from 6 to 26 lists (List 1
    capacity 256, Lists 2–26 capacity 64), paginated 6-column list view/selection, list
    copy/transfer/move/swap, 26-list sub-names/colours, 26-list sort/delete/get/clear, configurable
    X/Y list selection for 2-var regression/savefunc/residuals/scatter/XY-line graphs,
    modern `L2` list serialization with legacy 5-extra-list snapshot compatibility, session v19
    persistence with v1–v5 restore compatibility, Tools entries, UI screenshots and tests.

17. **Geometry interaction/background pass 6** — pointer drag-stroke editing and object dragging, live expression labels with local slider variable S and A–Z variables, on-canvas slider controls, object animation start/tick/stop, ASCII P2/P3 background image import with Grid/Off/Image/Image+Grid and tone settings, GEO3 serialization with GEO1/GEO2 compatibility, session v19 persistence with v1–v7 restore compatibility, Tools entries, screenshots and tests.

18. **3D Graph shading/intersection pass 7** - depth-sorted filled-triangle diffuse shading for all six
    templates with Wire/Shaded/Shaded+Wire styles and FORMAT cycling; arbitrary heightfield pair and
    function-vs-expression numeric intersection curves (20x20 grid, <=64 rendered segments, ranges
    report, magenta overlay); analytic pair curve sampling; session v19 style/curve persistence with
    v1-v7 restore compatibility; Tools entries, screenshots and tests.

19. **Spreadsheet capacity expansion pass 8** - raised sparse sheet capacity from 128 to **512**
    populated cells with a **16 KiB** raw cell-text budget (128-byte cell cap, clipboard still
    128 cells), expanded CSV/sequence budgets and formula-statistics aggregation (array-backed
    256 numeric values while still counting all numeric cells), `sheet_text_used` JSON state,
    and host boundary tests for 512 cells and the 16 KiB text budget.

20. **Statistics 999-value lists & compact session pass 9** - replaced fixed List 1 (256) and Lists 2-26
    (64) arrays with heap-backed per-file vectors supporting up to **999 values per list** for all 26 lists;
    added a **2,048-value global budget** across the six list files (overflow returns Blocked), 999-capacity
    copy/transfer/move/swap, `list seq <list> <count> <start> <step>`, `stats row <1..999>` and UP/DOWN
    scrolling over an 8-row list viewport with actual row numbers, 999-value statistics support in
    `statistics()`, and compact **L3 base64** list snapshots in session v19 (automatically choosing shorter
    L2/legacy-compatible encoding), with host capacity/budget/session/render tests and UI screenshot 80.

21. **Spreadsheet 4096-cell heap storage & compact session pass 10** - replaced the fixed 512-cell
    sheet array with a heap-backed row-major sorted vector (binary-search `sheet_find`, 4096 populated-cell
    cap, 16 KiB text budget, clipboard still 128 cells, Application object shrunk by ~20 KiB), compact
    **S4 varint + base64** sheet payload in the session schema v9+ (now v10; v5-v8 inline sheet records still restore),
    `sheet_session_bytes` JSON estimate, dense 4096-cell boundary/capacity tests, 2028-cell compact
    session roundtrip within the 32 KiB envelope, and UI screenshot 81 showing a 4082-cell sheet.

22. **Geometry curves, animation timeline & binary images pass 11** - added 2-16 point strokes and
    cubic Bezier sampling (GEO4 serialization with GEO1/GEO2/GEO3 restore compatibility), animation
    timeline pause/resume, loop on/off, speed 1-8, seek/step scrubbing and on-canvas progress/ticks,
    binary P5/P6 PGM/PPM and uncompressed 24/32-bit BMP background import with `\xHH` escaped
    binary storage, session v19 timeline persistence, host engine/UI tests and screenshot 82.

23. **3D Graph lighting/shadow/implicit pass 12** - added five lighting presets (Studio, Headlight,
    Directional, Ambient, Rim) with view-space two-sided diffuse + Blinn specular shading and RGB565
    channel clamping, projected floor drop shadows with on/off toggle, lowercase `z` expression
    variable, bounded general implicit-surface intersection solver `graph3d intersect imp <F(x,y,z)>`
    on heightfield and parametric sphere/cylinder grids (up to 64 segments + ranges report), session
    v11 persistence of light/shadow state, host render-difference/roundtrip tests and screenshot 83.

24. **Geometry JPEG/PNG decoding pass 13** - added baseline JPEG background import via the existing
    bounded preview decoder (RGB565->luma), an in-tree bounded PNG decoder (8-bit gray/RGB/indexed/
    RGBA, non-interlaced, zlib/DEFLATE stored/fixed/dynamic blocks, PNG filters 0-4), `memory
    savehex`/`memory appendhex` binary storage helpers, host PNG/JPEG/malformed-image tests and
    screenshot 84 showing a JPEG gradient background behind geometry objects.

25. **Dyna/Financial/Prob Sim depth pass 14** - Dyna auto-play/stop, loop, speed 1-4 and
    coefficient stepping tick with Setup rows/status; Financial Solve-For/Target bounded numeric
    bracketing+bisection solver, 4-tab amortization schedule table (10 rows/page), bond memo output
    and coupon-day tool; Prob Sim per-type settings (coin bias/dice faces/spinner segments/marble
    colors/random max), reproducible PRNG seed, refresh rate and incremental tick; session v19
    persistence, host tests, and screenshots 85-87.

26. **Database feature depth pass 15** - periodic-table/constants search/filter with match highlighting and
    filtered next/previous; editable element atomic weights and CODATA constant values (up to 8 overrides each,
    reset, CODATA originals preserved, store/export use overrides); three-tab My Drawer with pin/unpin/open up to
    12 items; `db export elements|constants` to spreadsheet (PERIODIC 595 cells / CONSTANTS 144 cells); Database
    Tools entries; session v19 persistence/validation; flash reclamation replacing incidental long double uses in
    expression.cpp/pylite.cpp with double (~16,896 bytes of quad-precision soft-float/sqrtl helpers removed);
    host tests and screenshots 88-90.

27. **Geometry image transforms and multi-object keyframe tracks pass 16** - bounded background crop
    (normalized x0/y0/x1/y1 0..1, min span 1/32, reset), quarter-turn rotation 0/90/180/270, H/V flips and transform
    reset with inverse-mapped render, label/JSON state and clear/import reset; shared multi-object animation timeline
    with up to 4 object tracks x 3 linearly interpolated keyframes (`geom track add|key|select|remove|clear`) while
    preserving single `geom animate`/pause/loop/speed/seek/tick behavior, multi-lane timeline rendering and keyframe
    markers; session v19 persistence (validated 4x3 tracks, crop/rotation/flips, v1-v13 restore and v13 animation-to-track
    conversion); host tests and screenshots 91-92.

28. **Flash reclamation and Geometry arbitrary-angle/scale resampling pass 17** - firmware-only throw stubs
    (components/ui/throw_stubs.cpp) replace libstdc++ exception class/typeinfo/throw helpers with abort stubs
    (7,024 bytes measured saving); a Lanczos log-gamma helper in distributions.cpp replaces std::lgamma and removes
    the standalone libm lgamma helper; Geometry background adds `geom bg angle <deg>|reset` (-360..360) and
    `geom bg scale <factor>|reset` (0.125..8) with inverse scale/rotation/quarter-turn/flip/crop mapping, bilinear
    resampling, labels/JSON/Tools/reset state, session v19 persistence/validation and v14/v13 restore conversion;
    host tests and screenshot 93.

29. **Geometry measurement-box icon suite pass 18** - 18 bounded 12x12 vector glyphs covering the CG100
    measurement palette (coordinates, distance/length, slope, angle, supplementary angle, radius, circumference,
    perimeter, area, equation, vector components, tangency, congruence, incidence, rotation angle, scale of dilation,
    label/text, expression), contextual active-icon highlighting from the selected object, per-line measurement
    icons, word-wrapped measurement rows, JSON icon count/mask, deterministic render tests and screenshot 94.

30. **Independent X/Y scale, shear, pan and math-helper reclamation pass 19** - Geometry background adds
    `geom bg scale X [Y]|reset` (independent X/Y 0.125..8), `geom bg shear SHX [SHY]|reset` (-1..1, det >= 0.25),
    and `geom bg pan PX [PY]|reset` (-1..1) with inverse-mapped bilinear resampling, bounds validation, label/JSON/
    Tools state, session v19 validation and v15 uniform-scale conversion; compact in-house expm1/log1p/erfc and
    hyperbolic/complex-trig helpers replace ~7.5 KiB of libm helpers, making the pass-19 image 2,864 bytes smaller
    than pass 18 and restoring 16,848 bytes free; host tests and screenshot 95.

31. **16-bit and Adam7-interlaced PNG decoding and math-helper reclamation pass 20** - in-tree PNG decoder now
    accepts 8/16-bit gray/RGB/indexed/RGBA (indexed 8-bit; 16-bit high-byte sample extraction), non-interlaced and
    Adam7-interlaced 7-pass rows (per-pass filters/reset), bounded 40,000-byte inflate expected size, high-byte
    luminance test, Adam7 pixel-equality test, malformed/oversize rejection and screenshot 96; compact in-house
    fmod/remainder/hypot/round helpers replace ~2.4 KiB libm functions, making the image 880 bytes smaller than
    pass 19 despite the PNG support and raising free space to 17,728 bytes.

32. **3D Graph procedural textures and transparency pass 21** - 5 procedural per-quad textures
    (None/Checker/Stripes/Bands/Rings) modulate shaded colors with bounded lighting presets; opacity 10..100%
    blends RGB565 triangle spans against framebuffer pixels while keeping the shadow pass opaque, with
    `graph3d transparent on|off` preset; status line flags texture/opacity; JSON and validated session v19
    persistence (v16 restores default texture/alpha); deterministic texture/alpha frame tests and screenshot 97;
    flash headroom preserved at 14,528 bytes free.

33. **Low-bit PNG decoding and math-helper reclamation pass 22** - in-tree PNG decoder accepts
    1/2/4-bit grayscale and indexed samples (MSB-first packed scanlines, 1-byte filter stride,
    grayscale sample scaling to 0..255, palette-index bounds checks) alongside 8/16-bit modes,
    non-interlaced and Adam7 passes; equivalence tests against RGB8 and 8-bit gray backgrounds,
    2-bit indexed Adam7 equality, malformed/truncated/no-palette/bad-depth rejection, session v19
    background pixel/transform roundtrip test and screenshot 98. Compact in-house pow/asin/acos/log10
    helpers replace the libm functions (5,520 bytes reclaimed on the pre-feature image); the image is
    5,312 bytes smaller than pass 21 while adding low-bit PNG support, raising free space to 19,840 bytes.

34. **Decimal/rounding reclamation and 3D ray-marched self-shadowing pass 23** - in-house
    `parse_double_calc` (decimal/scientific/sign/leading-zero/inf/nan parsing with bounded scaling and
    ERANGE) plus `trunc/floor/ceil/round_calc` helpers and manual FastIn integer/decimal parsing replace
    libm strtod/strtol/strtoll and direct floor/ceil/trunc/round calls; tests cover parser bounds and
    rounding. 3D Graph adds `graph3d selfshadow on|off` (default off) with 12-step ray-marched heightfield
    self-shadowing toward the world light (0.30 diffuse/specular occlusion factor), status `SS`, JSON
    `graph3d_self_shadow`, Tools entry, deterministic frame-difference test, session v19 persistence with
    v17 default conversion and screenshot 99. The pre-feature reclamation build was 64 bytes smaller than
    pass 22; the final image is 752 bytes smaller than pass 22 despite the new feature, leaving 20,592 bytes
    free in the unchanged 1 MiB factory partition.

35. **Geometry per-track easing and keyframe table pass 24** - Geometry timeline tracks support per-object
    easing modes Linear/Ease-In/Ease-Out/Ease-In-Out/Step (`geom track easing <slot> <mode>`), persisted in
    session v19 with v18 sessions defaulting to linear; deterministic interpolated-position tests verify
    ease-in/ease-out/ease-in-out/step values and edit guards. On-canvas timeline lanes show per-track easing
    badges plus a selected-track keyframe table row (`KEY Tn MODE | f...`); `geom track table [slot]` returns
    a full text table and JSON adds `geom_track_easing` and `geom_keyframes`; Tools entries added; screenshot
    100 added. The final image is 3,168 bytes larger than pass 23 (17,424 bytes free, ~1.7%, still within the
    unchanged 1 MiB factory partition) and stays 11,024 bytes below the 1,042,176-byte checkpoint.

36. **Graph/Table row operations, Spreadsheet settings/batch format and Database prose/series pass 30** -
    Graph/Table adds a materialized custom-row table (heap vector, cap 64) with `table row add|insert|delete|edit`,
    `table delete`/`table range` reset, Tools entries and JSON `table_row_count`/`table_custom`; row operations on a
    `table list` domain edit the linked statistics list under its 999/2,048-value budget, and table/Graph-Link store use
    the custom x values. Spreadsheet adds RAM-only auto-recalculation (`sheet autorecalc|auto recalc on|off|toggle`),
    manual recalculation cache (`sheet recalc`, `sheet_cache_count`, header `MANUAL`), cursor-move-after-edit setting
    (`sheet cursormove|cursor move on|off|toggle`, header `NOADV`), selection-wide batch format tokens/cycles
    (`sheet format [A1:B2|current] ...`, `next|align|number|reset`) and Tools entries, with JSON flags
    `sheet_auto_recalc`/`sheet_cursor_move`. Database adds generated per-element prose (`db blurb`, element detail and
    zoom card) and series highlighting (`db series next|prev|all|clear|<category>`, orange periodic-cell borders, JSON
    `db_series`). Pass-30 compaction (shared range parser, shared category/blurb table, case-insensitive and on/off/token
    helpers, heap-vector table rows) leaves the rev3 image 1,038,768 bytes with 9,808 bytes free and host tests at
    2,100 assertions (including render-difference checks for MANUAL/NOADV headers and series borders);
    session schema stays v19 and the 32,768-byte envelope is unchanged.

- Pass-25 CG100 keypad layout/physical legends, pass-26 Distribution list-store + Graph linear templates, pass-27 Equation guided flow + repeated-root multiplicity + Newton residuals + Graph/Table domain/list parameters, pass-28 compact JSON reclamation + Equation solver setup/exact display + Graph styling/Graph-Link + Database category filter, pass-29 Graph presets/active-window switching + Equation variable auto-detection/extended exact display + Database blurbs/zoom, and pass-30 Graph/Table row insert-delete-edit + Spreadsheet auto-recalc/cursor-move/batch format + Database per-element prose/series highlight: top row HOME/TAB◀/TAB▶/▲/PAGEUP, no keypad ON/OFF (side button owns wake/sleep), all 49 physical identities retained, white Fusion/GLB legends in two optimized sketches/extrudes; **9,808 bytes free** after pass-30 additions. Pass 32 (session v20) then persisted the Graph tab/more-slots/full 20-slot state/link/active-window/sketches/solve-result, Table custom rows, Spreadsheet settings, Database filter/series and Catalog view/history/pins, and the Fusion keypad/case were rebuilt in place with Segoe UI Semibold + Font Awesome 6 icons (black primaries with enlarged lower digits on white keycaps, carbon-black chassis, grey navigation specials, SHIFT-turquoise/ALPHA-orange alternates printed on the case in the gaps above their keys at uniform height, turquoise SHIFT / blank orange ALPHA keycaps, same two extrudes); the rev3 image reached 1,053,872 bytes in an enlarged 2 MiB factory partition (see verification below). The GLB still carries the previous export's legends pending external re-export.
- Host: `python firmware/tools/build_host.py` → **PASS 2155 assertions** (pass 25 keypad/layout + pass 26 Distribution/Graph template + pass 27 Equation/Graph-domain/list + pass 28 solver/exact/Graph-style/link/Database-category + pass 29 presets/active-window/auto-variable/extended-exact/Database-zoom + pass 30 table-row ops/Spreadsheet settings+format/Database prose+series + pass 32 session-v20 roundtrip/tamper/legacy-conversion checks included; the `--sanitize` UBSan build also passes 2155).
- ESP32-P4 rev3: `python firmware/tools/build_idf.py rev3` → **PASS**, **1,053,872 bytes**
  (`0x1014b0`, 1,039,952 bytes free / ~49.6% in the 2 MiB factory partition from `partitions.csv`, SHA-256
  `9b410dc456bb5ed42cdb67b20c659e0c9783fa002a919a490a1b6ea7a0edcf65`), built with `CONFIG_COMPILER_OPTIMIZATION_SIZE=y`. The factory partition was enlarged from the IDF-default 1 MiB because pass-31/32 growth (session v20) took the image 7,552 bytes past it; the board's flash is 16 MB and nvs/phy_init offsets are unchanged.
- Visual QA: 100 screenshots including statistics box/pie/NPP/histogram graphs, coloured list-file
  setup views, Statistics List 26 page / X-Y list Setup / configured scatter, 20-slot Graph editor,
  mixed Y/r/P/Param/inequality graph, Graph Solve with tangent sketch, split Table-with-Graph,
  Spreadsheet formatting/formula view/far-cell sparse scroll/multi-cell selection-paste/4082-cell 4096 capacity scroll, Conic
  Solve, Recursion Graph/Web, Geometry constructions/pointer/lock, 3D shaded sphere/cone/saddle,
  intersection curves, cylinder section/contour trace/sphere relationship, Geometry drag-slider-
  expr/background-image/animation/Bezier-stroke-timeline-BMP background, 3D directional-light
  shadow + implicit intersection, Geometry JPEG background, Dyna auto-speed, Financial amortization Table, Prob Sim seeded bias, Database search/edited weight/My Drawer/periodic-sheet export, Geometry crop/rotate/flip/arbitrary-angle-scale resampling background, independent XY scale/shear/pan background, 16-bit/Adam7 PNG background, 1/2/4-bit indexed PNG background, 3D textured/translucent sphere, 3D ray-marched self-shadow wavy surface, Geometry per-track easing and keyframe table, multi-track keyframes and measurement-box icon palette, Memory Main/Storage and Python file view.
- Dataset re-check: 936 images, 0 missing/corrupt/duplicate/orphan files.
- Loopback preview: `http://127.0.0.1:8765` verified HTTP 200 (`page=home`,
  `application_object_bytes=154888`, `db_tab=0`, `db_z=1`, `db_search=""`, `db_category=""`, `db_series=""`, `db_zoom=0`, `graph_link=false`, `graph_style=0`, `graph_active_window=0`, `table_row_count=11`, `table_custom=false`, `sheet_auto_recalc=true`, `sheet_cursor_move=true`, `sheet_cache_count=0`, `eq_lo=-10`, `eq_hi=10`, `eq_guess=1`,
  `db_drawer_count=0`, `db_weight_count=0`, `db_const_count=0`, `geom_bg_crop=[0,0,1,1]`, `geom_bg_rot=0`, `geom_bg_angle=0`, `geom_bg_scale=1`, `geom_bg_scale_x=1`, `geom_bg_scale_y=1`, `geom_bg_shear_x=0`, `geom_bg_shear_y=0`, `geom_bg_pan_x=0`, `geom_bg_pan_y=0`, `geom_track_count=0`,
  `geom_track_sel=0`, `dyna_speed=1`, `dyna_loop=true`,
  `prob_seed=305419896`, `prob_refresh=1`, `sheet_max_cells=4096`,
  `sheet_clip_max_cells=128`, `sheet_session_bytes=7`, `stats_list_max=999`,
  `stats_total_values=0`, `stats_total_value_budget=2048`, `stats_row=0`,
  `geom_track_easing=[]`, `geom_keyframes=[]`, `stats_list_count=26`, `graph3d_style=0`, `graph3d_light=0`, `graph3d_shadow=true`, `graph3d_self_shadow=false`, `graph3d_texture=0`, `graph3d_alpha=100`,
  `graph3d_curve_count=0`, `sheet_rows=999`, `sheet_cols=26`, `sheet_text_budget=16384`,
  `sheet_text_used=0`, `geom_anim_paused=false`, `geom_anim_loop=false`,
  `geom_anim_speed=1`, `physical_testing=false`, `frame.png` 9,474 bytes); host simulation
  boundaries unchanged.

## Remaining-gap disposition after pass 32

- **Closed in pass 25/26/27/28/29/30/32:** 49-key CG100 keypad layout/legends (no keypad ON/OFF; side button owns wake/sleep), 26-letter ALPHA and SHIFT alternates, Distribution Tools `STORE PROBABILITIES IN LIST` (`dist store`) and `dist compute`, Graph linear `ax+by+c=0` and point-slope `y-y1=m(x-x1)` templates in Tools/commands, Equation Type→Degree/Unknowns→Editor→Result flow with 6-unknown simultaneous systems, repeated-root multiplicity, Newton solver with selectable/auto-detected variable and Lft/Rgt residuals, Graph domain suffix `,[a,b]`, parameter sweep and statistics-list parameter inputs (up to 4 variants), Table list-domain selection, adjustable Equation Solver bounds/initial guess, extended exact quadratic rational/radical/complex display, Graph line styles/color overrides/Graph-Link crosshair, Graph built-in presets and split active-window switching, Database category filtering/blurbs/element zoom, Graph/Table custom and list-domain row add/insert/delete/edit/clear with tools, Spreadsheet auto-recalc/manual cache/cursor-move settings and selection-wide batch format cycles, Database per-element prose plus series highlight, session-v20 persistence of the Graph/Table/Spreadsheet/Database/Catalog UI state that was RAM-only in v19, and the Segoe UI Semibold + Font Awesome Fusion keypad/case redesign with CG100-style case-printed turquoise/orange alternates, carbon-black case, white/grey keycaps and coloured SHIFT/ALPHA keycaps (same two legend extrudes, saved and tidied in Fusion, placements verified after restart/reopen).
- **Out of scope by hardware/transport:** physical MicroPython 1.9.4 parity, E-CON5 CLAB transport/sensors/calibration, USB/@MainMem filesystem and Casio `.g4m/.g4p/.bmp/.g3p/.s4n/.s4t/.dat` binary compatibility, camera sensor/photo storage qualification, E-CON5/Radio/OS update flows, exam hardware witness/D50 and two-calculator unlock. These remain simulated, unavailable, or explicitly bounded.
- **Out of scope by bounded firmware/session architecture:** dense 999x26x6 statistics/list storage and 25,974-cell spreadsheet persistence beyond the 2,048-value and 4,096-cell/16 KiB/32,768-byte session budgets; full CAS/arbitrary precision; true light-space shadow maps, HDRI/UV bitmap textures, general implicit-implicit 3D solvers; progressive JPEG/APNG/bicubic resampling; full MicroPython language/imports; progressive/animated image codecs and arbitrary keyframe timelines. Core CG100 workflows remain usable within the documented bounds.
- **Optional polish (not required for CG100 familiarity):** per-icon interactive geometry constraints, element images in Database, custom preset/template editor, real-time Dyna/probability timers, calendar coupon conventions and rounding compliance.

## Highest-value remaining gaps (next passes)

1. Spreadsheet full dense 999x26/25,974-cell capacity and a larger persistence envelope beyond the
   4096-cell / 16 KiB text budget and 32,768-byte session limit, multi-cell fill/format dialogues
   and a full colour-picker dialog.
2. Statistics full dense 26x999x6 capacity beyond the 2,048-value global/session budget, batch
   multi-list operations UI, custom graph styling/outlier options, test graphs/result-save-in-list,
   sinusoidal/logistic initial-guess controls; custom Graph function template editor (the seven
   built-in families are now present); Equation exact display beyond small-integer quadratics
   (cubic/quartic symbolic/radical forms); Database element images and custom import/cell-format
   export.
3. Geometry per-icon interactive measurement constraints/locks/paste, progressive JPEG/animated PNG,
   perspective or bicubic image resampling, arbitrary easing curves/keyframe lists beyond 3/track; 3D Graph true light-space
   shadow maps/soft shadows (bounded ray-marched heightfield self-shadowing is present), UV-mapped
   bitmap/image textures or HDRI/bump maps, per-pixel depth-peeled transparency and a general
   implicit-implicit 3D curve solver.
4. Database remaining edges (element images, custom element/data import or cell-format export);
   remaining Dyna/Financial/Prob Sim edges (real-time timer,
   continuous discrete-field solving, calendar coupon dates, weighted/multi-column probability models).
5. Full MicroPython/ECON5 hardware transport and physical hardware qualification remain
   out of scope/simulated as documented above; E-CON5 and camera boundaries stay explicit.
