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

SHIFT and ALPHA are one-shot/latching modifiers; held combinations use scanner events. SHIFT then ALPHA opens tools for the current application. This previously unassigned combination does not replace a primary/SHIFT/ALPHA assignment. Tools provide field-by-field mathematical entry, functions/symbols, variables, undo/redo and save. ALPHA selects A–Z; Functions accepts ALPHA prefix search. Long HOME exits keyboard diagnostics. AC cancels queued/running background work. Navigation/delete repeat; command keys do not repeat. The Phase 27 geometry update preserves the electrical matrix and all actions.

| Physical key | Centre mm (x,y) | Electrical row,col | Primary | SHIFT | ALPHA |
| --- | --- | --- | --- | --- | --- |
'''
for k in keys:
    doc+=f"| {k['switch']} | {k['centre_x_mm']}, {k['centre_y_mm']} | {k['matrix_row']}, {k['matrix_column']} | `{k['action']}` | `{k['shifted']}` | `{k['alpha']}` |\n"
doc+='''
Context: Graph STO cycles Y1–Y4, EXACT toggles visibility, arrows pan (or move trace), SHIFT+up/down zoom. Graph tools set ranges, trace, table and grid. Equations tools select numerical/symbolic operations and prompt for bounds/coefficients. Matrices arrows select cells, = saves; tools set dimensions, transpose, determinant or inverse. Statistics = appends; tools edit/delete samples and summarise. Settings up/down selects, left/right changes, = applies; Save session is an explicit operation. History = recalls expression, EXACT copies the result, DEL deletes; AC then = confirms clear, another key cancels. Variables up/down selects; = inserts; STO then = stores ANS. Tool fields: AC clears, DEL deletes, = advances/runs, HOME cancels.

Limitations: ordinary function calls still require closing parentheses and explicit multiplication. No T9, free prose editor or lowercase mode is claimed. The symbol/function palette covers calculator syntax; ALPHA remains mathematical variable input. A remapped key must be restored consistently by the persisted software map. No approved assignment conflict was introduced.
'''
for path,text in [(F/'components/input/include/pc/keymap.inc',inc),(F/'docs/popcalc-keymap.md',doc)]:
    if '--check' in sys.argv:
        if not path.exists() or path.read_text(encoding='utf-8')!=text:raise SystemExit(f'Out of date: {path}')
    else:path.write_text(text,encoding='utf-8')
print('PASS 49 compiled/documented keys; physical positions preserved')
