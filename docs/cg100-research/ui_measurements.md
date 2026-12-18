# Measured UI geometry, chrome and palette (from official v2.20 manual captures)

Measured directly from all unique 384×216 raw screen captures embedded in the official
*fx-CG100 / fx-1AU GRAPH Software User's Guide v2.20 EN* PDF, plus the 386×218 variants
(which are the same 384×216 screen with a 1 px black frame around it).

| Item | CG100 (384×216 px) | Scaled to pop!calc 854×480 (×2.224) |
|---|---|---|
| Logical screen | 384 × 216, 16-bit color | 854 × 480 logical firmware canvas |
| Top status bar | 23 px tall (rows 0–22), black `#000000`, white text/icons; present on every 384×216 capture measured (175/175 raw captures) | ≈51 px |
| Bottom tab bar | 22–23 px tall (rows 193–215 on most screens), black, white text; active tab white fill + black text + chevron edge; inactive black fill + white text; left/right gutters `\|←` and `→\|` | ≈49 px |
| App window without tabs | 193 px (rows 23–215) | ≈429 px |
| App window with visible tabs | 170 px (rows 23–192) | ≈378 px |
| Tab bar hidden on graph | frees ~23 px (~12% more graph height); restored with PAGE UP | frees ~49 px |
| Border around 384×216 in some PDF figures | 1 px black frame (386×218 asset) | — |

## Palette
Exact/near-exact colors sampled from the manual captures:

- UI base: pure white `#FFFFFF`, pure black `#000000`; blue titles `#0000FF`; icon blue `#006DE6`; pale blue icon shade `#94CEFF`.
- Graph / status accents: cyan `#00FFFF` (grid/cursor), red `#FF0000`, magenta `#FF00FF`, green `#00FF00` / `#008000`, yellow `#FFFF00`.
- Data/graph 7-color palette named in the manual: Black, Blue, Red, Magenta, Green (default), Cyan, Yellow.
- Popup/dialog scrim: 50 % checkerboard/stipple over the existing app window, leaving the work screen visible.
- Selected row: black fill + white text (inverse); selected option circle inverts too. Selected HOME tile: black rounded rectangle behind the icon only.

## Typography and density
- Rounded pixel sans for titles/menus; fixed-column monospace-like alignment in settings/forms (label : value, values right-aligned).
- Natural Textbook Display for math input/output; results right-justified.
- Row pitch roughly 18–24 px; margins ~4–12 px.
- HOME = 4 columns × 3 rows (12 tiles per page, 20 apps over 2 pages), white circled shortcut badges `1–9` then `A–K` at icon top-right; labels below icons.

## Notes
- The official manual PDF repeats a 478×477 Casio logo/watermark once per page; it is not a UI screenshot and is excluded from the reference dataset.
- pop!calc currently renders 854×480 logical pixels (2.224× the CG100's 384×216), so CG100 chrome proportions should be scaled rather than copied pixel-for-pixel. See `ux_patterns.md` for concrete P0/P1/P2 recommendations.
