"""Repair only the dedicated TPS63070 symbol's stale library/cache metadata.

Pin trees, live component assignments, nets and all PCB files are untouched.
Idempotent. Independent final audit strips just these two properties to compare.
"""
from pathlib import Path
import sexpdata as s

H = Path(__file__).resolve().parents[1]
FP = 'popcalc:Texas_RNM0015A_TPS63070_2.5x3mm'
DESC = ('TI TPS63070RNMR, RNM0015A 15-terminal VQFN-HR; manufacturer-derived '
        'local lands assigned. Copper gaps 0.15 mm need designer/fabricator approval; '
        'no extra EP16. Not a layout or assembly qualification.')

def tag(x):
    return str(x[0]) if isinstance(x, list) and x else ''

for rel, name in [('libraries/symbols/popcalc.kicad_sym', 'TPS63070_RNM15'),
                  ('schematics/power.kicad_sch', 'popcalc:TPS63070_RNM15')]:
    path = H / rel
    doc = s.loads(path.read_text(encoding='utf8'))
    pool = doc if rel.endswith('.kicad_sym') else next(x for x in doc if tag(x) == 'lib_symbols')
    sym = next(x for x in pool if tag(x) == 'symbol' and x[1] == name)
    for prop in sym:
        if tag(prop) == 'property' and prop[1] in ('Footprint', 'Description'):
            prop[2] = FP if prop[1] == 'Footprint' else DESC
    path.write_text(s.dumps(doc) + '\n', encoding='utf8')
    print(rel + ': only default Footprint/Description in TPS63070 symbol updated')
