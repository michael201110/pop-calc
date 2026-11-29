# pop!calc keyboard map

The JSON map is authoritative; `pc/keymap.inc` is generated and compiled by the input component. Physical centres follow the current Fusion geometry: 11.5 mm scientific/navigation rows and 13 mm numeric rows. The existing PCB still needs the separately reviewed 44-switch placement correction. All logical assignments and electrical matrix addresses are preserved. Regenerate with `python firmware/tools/keymap.py`; verify with `--check`.

SHIFT and ALPHA are one-shot/latching modifiers; held combinations use scanner events. SHIFT then ALPHA opens tools for the current application. This previously unassigned combination does not replace a primary/SHIFT/ALPHA assignment. Tools provide field-by-field mathematical entry, functions/symbols, variables, undo/redo and save. ALPHA selects A–Z; Functions accepts ALPHA prefix search. Long HOME exits keyboard diagnostics. AC cancels queued/running background work. Navigation/delete repeat; command keys do not repeat. The Phase 27 geometry update preserves the electrical matrix and all actions.

| Physical key | Centre mm (x,y) | Electrical row,col | Primary | SHIFT | ALPHA |
| --- | --- | --- | --- | --- | --- |
| SW1 | 12.5, 71.02 | 1, 1 | `:SHIFT` | `:SHIFT` | `A` |
| SW2 | 26.5, 71.02 | 1, 2 | `:ALPHA` | `:ALPHA` | `B` |
| SW3 | 40.5, 71.02 | 1, 3 | `:HOME` | `:APPS` | `C` |
| SW4 | 12.5, 82.52 | 1, 4 | `sin(` | `asin(` | `D` |
| SW5 | 26.5, 82.52 | 1, 5 | `cos(` | `acos(` | `E` |
| SW6 | 82.5, 71.02 | 1, 6 | `:BACK` | `:DELETE` | `F` |
| SW7 | 82.5, 82.52 | 1, 7 | `:CLEAR` | `:HOME` | `G` |
| SW8 | 12.5, 94.02 | 2, 1 | `ln(` | `exp(` | `H` |
| SW9 | 26.5, 94.02 | 2, 2 | `log(` | `10^(` | `I` |
| SW10 | 40.5, 94.02 | 2, 3 | `sqrt(` | `^(1/2)` | `J` |
| SW11 | 68.5, 94.02 | 2, 4 | `^` | `:POWER` | `K` |
| SW12 | 82.5, 94.02 | 2, 5 | `/` | `:FRACTION` | `L` |
| SW13 | 12.5, 105.52 | 2, 6 | `(` | `(` | `M` |
| SW14 | 26.5, 105.52 | 2, 7 | `)` | `)` | `N` |
| SW15 | 40.5, 105.52 | 3, 1 | `pi` | `e` | `O` |
| SW16 | 54.5, 105.52 | 3, 2 | `e` | `ans` | `P` |
| SW17 | 68.5, 105.52 | 3, 3 | `:STORE` | `A` | `Q` |
| SW18 | 82.5, 105.52 | 3, 4 | `*` | `*` | `R` |
| SW19 | 12.5, 117.02 | 3, 5 | `tan(` | `atan(` | `S` |
| SW20 | 26.5, 117.02 | 3, 6 | `:GRAPH` | `:HOME` | `T` |
| SW21 | 40.5, 117.02 | 3, 7 | `:SETTINGS` | `:POWER` | `U` |
| SW22 | 54.5, 117.02 | 4, 1 | `-` | `-` | `V` |
| SW23 | 68.5, 117.02 | 4, 2 | `ans` | `:HISTORY` | `W` |
| SW24 | 82.5, 117.02 | 4, 3 | `x` | `A` | `X` |
| SW25 | 40.5, 82.52 | 4, 4 | `:LEFT` | `:LEFT` | `Y` |
| SW26 | 54.5, 71.02 | 4, 5 | `:UP` | `:ZOOMIN` | `Z` |
| SW27 | 54.5, 82.52 | 4, 6 | `:EQUALS` | `:EQUALS` | `A` |
| SW28 | 54.5, 94.02 | 4, 7 | `:DOWN` | `:ZOOMOUT` | `B` |
| SW29 | 68.5, 82.52 | 5, 1 | `:RIGHT` | `:RIGHT` | `C` |
| SW30 | 13.5, 130.02 | 5, 2 | `7` | `7` | `D` |
| SW31 | 30.5, 130.02 | 5, 3 | `8` | `8` | `E` |
| SW32 | 47.5, 130.02 | 5, 4 | `9` | `9` | `F` |
| SW33 | 64.5, 130.02 | 5, 5 | `(` | `(` | `G` |
| SW34 | 81.5, 130.02 | 5, 6 | `)` | `)` | `H` |
| SW35 | 13.5, 143.02 | 5, 7 | `4` | `4` | `I` |
| SW36 | 30.5, 143.02 | 6, 1 | `5` | `5` | `J` |
| SW37 | 47.5, 143.02 | 6, 2 | `6` | `6` | `K` |
| SW38 | 64.5, 143.02 | 6, 3 | `*` | `*` | `L` |
| SW39 | 81.5, 143.02 | 6, 4 | `/` | `/` | `M` |
| SW40 | 13.5, 156.02 | 6, 5 | `1` | `1` | `N` |
| SW41 | 30.5, 156.02 | 6, 6 | `2` | `2` | `O` |
| SW42 | 47.5, 156.02 | 6, 7 | `3` | `3` | `P` |
| SW43 | 64.5, 156.02 | 7, 1 | `-` | `-` | `Q` |
| SW44 | 81.5, 156.02 | 7, 2 | `:EXACT` | `:EXACT` | `R` |
| SW45 | 13.5, 169.02 | 7, 3 | `0` | `0` | `S` |
| SW46 | 30.5, 169.02 | 7, 4 | `.` | `.` | `T` |
| SW47 | 47.5, 169.02 | 7, 5 | `*10^` | `e` | `U` |
| SW48 | 64.5, 169.02 | 7, 6 | `+` | `+` | `V` |
| SW49 | 81.5, 169.02 | 7, 7 | `:EQUALS` | `:EQUALS` | `W` |

Context: Graph STO cycles Y1–Y4, EXACT toggles visibility, arrows pan (or move trace), SHIFT+up/down zoom. Graph tools set ranges, trace, table and grid. Equations tools select numerical/symbolic operations and prompt for bounds/coefficients. Matrices arrows select cells, = saves; tools set dimensions, transpose, determinant or inverse. Statistics = appends; tools edit/delete samples and summarise. Settings up/down selects, left/right changes, = applies; Save session is an explicit operation. History = recalls expression, EXACT copies the result, DEL deletes; AC then = confirms clear, another key cancels. Variables up/down selects; = inserts; STO then = stores ANS. Tool fields: AC clears, DEL deletes, = advances/runs, HOME cancels.

Limitations: ordinary function calls still require closing parentheses and explicit multiplication. No T9, free prose editor or lowercase mode is claimed. The symbol/function palette covers calculator syntax; ALPHA remains mathematical variable input. A remapped key must be restored consistently by the persisted software map. No approved assignment conflict was introduced.
