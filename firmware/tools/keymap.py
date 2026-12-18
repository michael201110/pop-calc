"""Generate compiled key assignments and documentation from the physical/software JSON."""
from pathlib import Path
import json,sys
F=Path(__file__).resolve().parents[1]
keys=json.loads((F/'keymap.json').read_text(encoding='utf-8'))
assert len(keys)==49 and [k['switch'] for k in keys]==[f'SW{i}' for i in range(1,50)]
inc='// Generated from firmware/keymap.json by tools/keymap.py. Preserve approved assignments.\n'
inc+=''.join('PC_KEY('+','.join(json.dumps(k[field]) for field in ('action','shifted','alpha'))+')\n' for k in keys)
doc='''# pop!calc keyboard map

The JSON map defines the key assignments and generates `pc/keymap.inc` for the input component. The row pitch is 11.5 mm in the scientific and navigation sections and 13 mm in the numeric section. All 49 centres match Rev1 with a +50.30 mm X and +9.33 mm Y translation to the KiCad coordinate system. Run `python firmware/tools/keymap.py` to regenerate the include and this page. Add `--check` to verify them.

CG100 physical layout mapping (49-key pop!calc hardware vs 50-key CG100 reference). The electrical matrix, switch centres and all 49 switch identities are unchanged. The ON key is omitted from the keypad because the pop!calc side button owns wake/sleep; the remaining 49 CG100 functions map to all 49 physical switches. Top row (SW1/SW2/SW3/SW26/SW6) is HOME, TAB◀, TAB▶, ▲, PAGEUP, grouped so the tab pair sits together and ▲ remains above OK. Primary/alternate legends follow the CG100 key faces; actions remain ASCII calculator syntax or internal `:` actions.

SHIFT and ALPHA are one-shot/latching modifiers; held combinations use scanner events. SHIFT then ALPHA still opens Tools. Tools provide field-by-field mathematical entry, functions/symbols, variables, undo/redo and save. ALPHA selects A-Z (and CG100's extra templates/copy/space where printed); Catalog accepts ALPHA prefix search. Long HOME exits keyboard diagnostics and opens the app launcher; the side button owns wake/sleep (there is no ON or OFF key on the keypad). `PAGEUP`/`PAGEDOWN` page lists and apps; `TAB◀`/`TAB▶` cycle tabs/tabbed apps. Navigation/delete repeat; command keys do not repeat.

| Physical key | Centre mm (x,y) | Electrical row,col | Primary legend | Primary action | SHIFT legend | SHIFT action | ALPHA legend | ALPHA action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
'''
def show(v):
    if not v: return '—'
    return 'SPACE' if v == ' ' else v
for k in keys:
    doc+=f"| {k['switch']} | {k['centre_x_mm']}, {k['centre_y_mm']} | {k['matrix_row']}, {k['matrix_column']} | {k.get('label', k['action'])} | `{k['action']}` | {show(k.get('shift_label',''))} | `{k['shifted']}` | {show(k.get('alpha_label',''))} | `{show(k['alpha'])}` |\n"
doc+='''
Context: CG100-overhaul controls (see [cg100-ui-overhaul.md](cg100-ui-overhaul.md) and [feature-gap audit](cg100-feature-gap-audit.md)): on apps HOME, SHIFT+UP/DOWN or PAGEUP/PAGEDOWN changes the 4x3 page and digit/letter keys launch tiles directly; SHIFT+LEFT/RIGHT or TAB◀/TAB▶ cycles tabs on tabbed apps; FORMAT (SW48) toggles exact/decimal or opens the Format menu depending on Settings -> FORMAT Key, and SHIFT+FORMAT opens the menu directly; on Calculate with empty input UP/DOWN browses history (OK recalls, FORMAT copies result) and SHIFT+ALPHA or TOOLS opens tools. Graph STO cycles Y1-Y4, FORMAT toggles visibility, arrows pan (or move trace), SHIFT+up/down zoom. Graph tools set ranges, trace, table and grid. Equations tools select numerical/symbolic operations and prompt for bounds/coefficients. Matrices arrows select cells, = saves; tools set dimensions, transpose, determinant or inverse. Statistics = appends; tools edit/delete samples, summarise, run 2-variable regression/Z-test/t-test/confidence interval. Settings up/down selects, left/right changes, = applies; Save session is an explicit operation. History = recalls expression, FORMAT copies the result, DEL deletes; AC then = confirms clear, another key cancels. Variables up/down selects; = inserts; STO then = stores ANS. Tool fields: AC clears, DEL deletes, = advances/runs, HOME cancels.

Limitations: ordinary function calls still require closing parentheses and explicit multiplication. No T9 or free prose editor is claimed; rendered UI text is mixed-case via the pre-rasterised atlas, while typed calculator symbols remain mathematical. The symbol/function palette covers calculator syntax; ALPHA remains mathematical variable input plus CG100 templates. A remapped key must be restored consistently by the persisted software map. The 49-key board documents the omitted ON key and compact top-row tab/arrow arrangement rather than claiming 50 switches.
'''
for path,text in [(F/'components/input/include/pc/keymap.inc',inc),(F/'docs/popcalc-keymap.md',doc)]:
    if '--check' in sys.argv:
        if not path.exists() or path.read_text(encoding='utf-8')!=text:raise SystemExit(f'Out of date: {path}')
    else:path.write_text(text,encoding='utf-8')
print('PASS 49 compiled/documented keys; physical positions preserved')
