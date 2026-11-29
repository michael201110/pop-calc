"""Read-only production sheet survey for Phase 27 integration planning.

Normal Python (sexpdata). Writes JSON summaries; changes no design file.
"""
from pathlib import Path
import collections, json, sexpdata as sx

H = Path(__file__).resolve().parents[1]
tag = lambda x: str(x[0]) if isinstance(x, list) and x and not isinstance(x[0], (int, float)) else ''
one = lambda x, k: next((v for v in x if tag(v) == k), None)
kids = lambda x, k: [v for v in x if tag(v) == k]

def survey(path):
    root = sx.loads(path.read_text(encoding='utf8'))
    out = {'file': str(path.name), 'sheets': [], 'symbols': [], 'labels': collections.Counter(), 'hlabels': {}}
    for sh in kids(root, 'sheet'):
        title = next((p[2] for p in kids(sh, 'property') if tag(p) == 'property' and p[1] == 'Sheetname'), '?')
        inst = one(sh, 'instances')
        page = ''
        if inst is not None:
            proj = one(inst, 'project')
            if proj is not None:
                ent = kids(proj, 'path')
                if ent: page = str(one(ent[0], 'page')[1])
        n_at = one(sh, 'at')
        ix, iy = float(n_at[1]), float(n_at[2])
        n_size = one(sh, 'size')
        out['sheets'].append(dict(name=str(title), uuid=kids(sh, 'uuid')[0][1],
            at=[ix, iy], size=[float(n_size[1]), float(n_size[2])], page=page))
    for sym in kids(root, 'symbol'):
        props = {p[1]: p[2] for p in kids(sym, 'property') if tag(p) == 'property' and len(p) > 3}
        ref = props.get('Reference', '?')
        if ref.startswith('#'): continue
        out['symbols'].append(dict(ref=ref, value=props.get('Value', ''), lib=str(one(sym, 'lib_id') and one(sym, 'lib_id')[1]),
            footprint=props.get('Footprint', ''), unit=str(one(sym, 'unit') and one(sym, 'unit')[1])))
    for lab in kids(root, 'label'):
        out['labels'][str(lab[1])] += 1
    for lab in kids(root, 'hierarchical_label'):
        out['hlabels'][str(lab[1])] = dict(shape=str(lab[2][1]), pos=lab[3])
    return out

sheets = ['usb', 'storage', 'processor', 'power', 'keypad', 'exam', 'display', 'debug', 'camera']
result = {'root': survey(H / 'popcalc.kicad_sch')}
for s in sheets:
    result[s] = survey(H / 'schematics' / (s + '.kicad_sch'))
for s, v in result.items():
    if s == 'root':
        v['symbols'] = [x for x in v['symbols']]
    v.pop('labels', None) if not v['labels'] else (
        {k: c for k, c in v['labels'].items()})
out = H / 'validation/phase27-integration'
out.mkdir(parents=True, exist_ok=True)
(out / 'sheet-survey.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
# Compact console summary
print('ROOT sheets:', [(x['name'], x['page'] if isinstance(x['page'], str) else '') for x in result['root']['sheets']])
for s in sheets + ['root']:
    syms = result[s]['symbols']
    print(f"\n== {s}: {len(syms)} symbols ==")
    for x in syms:
        fp = ' [NO-FOOTPRINT]' if not x['footprint'] else ((' ' + x['footprint'].split(':')[-1][:28]) if ':' in x['footprint'] else ' UNASSIGNED(' + x['footprint'][:30] + ')')
        print(f" {x['ref']:5} {x['value'][:38]:38}{fp}")
    hl = sorted(result[s]['hlabels'])
    if hl: print(f" hlabels: {hl}")
