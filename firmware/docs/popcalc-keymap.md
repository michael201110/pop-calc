# pop!calc keyboard map

The JSON map defines the key assignments and generates `pc/keymap.inc` for the input component. The row pitch is 11.5 mm in the scientific and navigation sections and 13 mm in the numeric section. All 49 centres match Rev1 with a +50.30 mm X and +9.33 mm Y translation to the KiCad coordinate system. Run `python firmware/tools/keymap.py` to regenerate the include and this page. Add `--check` to verify them.

CG100 physical layout mapping (49-key pop!calc hardware vs 50-key CG100 reference). The electrical matrix, switch centres and all 49 switch identities are unchanged. The ON key is omitted from the keypad because the pop!calc side button owns wake/sleep; the remaining 49 CG100 functions map to all 49 physical switches. Top row (SW1/SW2/SW3/SW26/SW6) is HOME, TAB◀, TAB▶, ▲, PAGEUP, grouped so the tab pair sits together and ▲ remains above OK. Primary/alternate legends follow the CG100 key faces; actions remain ASCII calculator syntax or internal `:` actions.

SHIFT and ALPHA are one-shot/latching modifiers; held combinations use scanner events. SHIFT then ALPHA still opens Tools. Tools provide field-by-field mathematical entry, functions/symbols, variables, undo/redo and save. ALPHA selects A-Z (and CG100's extra templates/copy/space where printed); Catalog accepts ALPHA prefix search. Long HOME exits keyboard diagnostics and opens the app launcher; the side button owns wake/sleep (there is no ON or OFF key on the keypad). `PAGEUP`/`PAGEDOWN` page lists and apps; `TAB◀`/`TAB▶` cycle tabs/tabbed apps. Navigation/delete repeat; command keys do not repeat.

| Physical key | Centre mm (x,y) | Electrical row,col | Primary legend | Primary action | SHIFT legend | SHIFT action | ALPHA legend | ALPHA action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SW1 | 12.5, 71.02 | 1, 1 | HOME | `:HOME` | — | `:APPS` | — | `:NOOP` |
| SW2 | 26.5, 71.02 | 1, 2 | TAB◀ | `:TABPREV` | — | `:TABPREV` | — | `:NOOP` |
| SW3 | 40.5, 71.02 | 1, 3 | TAB▶ | `:TABNEXT` | — | `:TABNEXT` | — | `:NOOP` |
| SW4 | 12.5, 82.52 | 1, 4 | SETTINGS | `:SETTINGS` | — | `:SETTINGS` | — | `:NOOP` |
| SW5 | 26.5, 82.52 | 1, 5 | BACK | `:BACK` | — | `:BACK` | — | `:NOOP` |
| SW6 | 82.5, 71.02 | 1, 6 | PAGEUP | `:PAGEUP` | — | `:PAGEUP` | — | `:NOOP` |
| SW7 | 82.5, 82.52 | 1, 7 | PAGEDOWN | `:PAGEDOWN` | — | `:PAGEDOWN` | — | `:NOOP` |
| SW8 | 12.5, 94.02 | 2, 1 | SHIFT | `:SHIFT` | — | `:SHIFT` | — | `:NOOP` |
| SW9 | 26.5, 94.02 | 2, 2 | ALPHA | `:ALPHA` | — | `:ALPHA` | — | `:NOOP` |
| SW10 | 40.5, 94.02 | 2, 3 | VARIABLE | `:VARIABLE` | STO | `:STORE` | — | `:NOOP` |
| SW11 | 68.5, 94.02 | 2, 4 | CATALOG | `:CATALOG` | — | `:CATALOG` | — | `:NOOP` |
| SW12 | 82.5, 94.02 | 2, 5 | TOOLS | `:TOOLS` | — | `:TOOLS` | — | `:NOOP` |
| SW13 | 12.5, 105.52 | 2, 6 | XθT | `x` | → | `:CONVERT` | A | `A` |
| SW14 | 26.5, 105.52 | 2, 7 | a/b | `:FRACTION` | a b/c | `:MIXED` | B | `B` |
| SW15 | 40.5, 105.52 | 3, 1 | √ | `sqrt(` | x√ | `root(` | C | `C` |
| SW16 | 54.5, 105.52 | 3, 2 | ^ | `^` | log□ | `logb(` | D | `D` |
| SW17 | 68.5, 105.52 | 3, 3 | x² | `^2` | log | `log(` | E | `E` |
| SW18 | 82.5, 105.52 | 3, 4 | eˣ | `exp(` | ln | `ln(` | F | `F` |
| SW19 | 12.5, 117.02 | 3, 5 | , | `,` | : | `:` | G | `G` |
| SW20 | 26.5, 117.02 | 3, 6 | sin | `sin(` | sin⁻¹ | `asin(` | H | `H` |
| SW21 | 40.5, 117.02 | 3, 7 | cos | `cos(` | cos⁻¹ | `acos(` | I | `I` |
| SW22 | 54.5, 117.02 | 4, 1 | tan | `tan(` | tan⁻¹ | `atan(` | J | `J` |
| SW23 | 68.5, 117.02 | 4, 2 | ( | `(` | = | `=` | K | `K` |
| SW24 | 82.5, 117.02 | 4, 3 | ) | `)` | — | `)` | L | `L` |
| SW25 | 40.5, 82.52 | 4, 4 | ◀ | `:LEFT` | — | `:LEFT` | — | `:NOOP` |
| SW26 | 54.5, 71.02 | 4, 5 | ▲ | `:UP` | — | `:ZOOMIN` | — | `:NOOP` |
| SW27 | 54.5, 82.52 | 4, 6 | OK | `:OK` | — | `:OK` | — | `:NOOP` |
| SW28 | 54.5, 94.02 | 4, 7 | ▼ | `:DOWN` | — | `:ZOOMOUT` | — | `:NOOP` |
| SW29 | 68.5, 82.52 | 5, 1 | ▶ | `:RIGHT` | — | `:RIGHT` | — | `:NOOP` |
| SW30 | 13.5, 130.02 | 5, 2 | 7 | `7` | π | `pi` | M | `M` |
| SW31 | 30.5, 130.02 | 5, 3 | 8 | `8` | ∠ | `:ANGLE` | N | `N` |
| SW32 | 47.5, 130.02 | 5, 4 | 9 | `9` | i | `i` | O | `O` |
| SW33 | 64.5, 130.02 | 5, 5 | DEL | `:DELETE` | INS | `:INSERT` | — | `:NOOP` |
| SW34 | 81.5, 130.02 | 5, 6 | AC | `:CLEAR` | — | `:CLEAR` | — | `:NOOP` |
| SW35 | 13.5, 143.02 | 5, 7 | 4 | `4` | [ | `[` | P | `P` |
| SW36 | 30.5, 143.02 | 6, 1 | 5 | `5` | ] | `]` | Q | `Q` |
| SW37 | 47.5, 143.02 | 6, 2 | 6 | `6` | — | `6` | R | `R` |
| SW38 | 64.5, 143.02 | 6, 3 | × | `*` | — | `*` | S | `S` |
| SW39 | 81.5, 143.02 | 6, 4 | ÷ | `/` | — | `/` | T | `T` |
| SW40 | 13.5, 156.02 | 6, 5 | 1 | `1` | r | `r` | U | `U` |
| SW41 | 30.5, 156.02 | 6, 6 | 2 | `2` | θ | `theta` | V | `V` |
| SW42 | 47.5, 156.02 | 6, 7 | 3 | `3` | — | `3` | W | `W` |
| SW43 | 64.5, 156.02 | 7, 1 | + | `+` | °′″ | `:DMS` | X | `X` |
| SW44 | 81.5, 156.02 | 7, 2 | − | `-` | (−) | `-` | Y | `Y` |
| SW45 | 13.5, 169.02 | 7, 3 | 0 | `0` | ▣ | `:SELECT` | Z | `Z` |
| SW46 | 30.5, 169.02 | 7, 4 | . | `.` | COPY | `:COPY` | ␣ | `SPACE` |
| SW47 | 47.5, 169.02 | 7, 5 | ×10ˣ | `*10^` | CAPTURE | `:CAPTURE` | " | `"` |
| SW48 | 64.5, 169.02 | 7, 6 | FORMAT | `:EXACT` | MENU | `:EXACT` | Ans | `ans` |
| SW49 | 81.5, 169.02 | 7, 7 | EXE | `:EQUALS` | ≈ | `:APPROX` | — | `:NOOP` |

Context: CG100-overhaul controls (see [cg100-ui-overhaul.md](cg100-ui-overhaul.md) and [feature-gap audit](cg100-feature-gap-audit.md)): on apps HOME, SHIFT+UP/DOWN or PAGEUP/PAGEDOWN changes the 4x3 page and digit/letter keys launch tiles directly; SHIFT+LEFT/RIGHT or TAB◀/TAB▶ cycles tabs on tabbed apps; FORMAT (SW48) toggles exact/decimal or opens the Format menu depending on Settings -> FORMAT Key, and SHIFT+FORMAT opens the menu directly; on Calculate with empty input UP/DOWN browses history (OK recalls, FORMAT copies result) and TOOLS opens tools; SHIFT+ALPHA toggles A-LOCK for consecutive letters. Graph STO cycles Y1-Y4, FORMAT toggles visibility, arrows pan (or move trace), SHIFT+up/down zoom. Graph tools set ranges, trace, table and grid. Equations tools select numerical/symbolic operations and prompt for bounds/coefficients. Matrices arrows select cells, = saves; tools set dimensions, transpose, determinant or inverse. Statistics = appends; tools edit/delete samples, summarise, run 2-variable regression/Z-test/t-test/confidence interval. Settings up/down selects, left/right changes, = applies; Save session is an explicit operation. History = recalls expression, FORMAT copies the result, DEL deletes; AC then = confirms clear, another key cancels. Variables up/down selects; = inserts; STO then = stores ANS. Tool fields: AC clears, DEL deletes, = advances/runs, HOME cancels.

Limitations: ordinary function calls still require closing parentheses and explicit multiplication. No T9 or free prose editor is claimed; rendered UI text is mixed-case via the pre-rasterised atlas, while typed calculator symbols remain mathematical. The symbol/function palette covers calculator syntax; ALPHA remains mathematical variable input plus CG100 templates. A remapped key must be restored consistently by the persisted software map. The 49-key board documents the omitted ON key and compact top-row tab/arrow arrangement rather than claiming 50 switches.
