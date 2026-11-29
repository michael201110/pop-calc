from pathlib import Path
import json
import sexpdata as s
HW=Path(__file__).resolve().parents[1];C=json.loads((HW/'validation/phase8/connectivity.json').read_text());out={}
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k):return next(y for y in x if tag(y)==k)
for path in [HW/'popcalc.kicad_sch',*sorted((HW/'schematics').glob('*.kicad_sch'))]:
    for sym in s.loads(path.read_text(encoding='utf8')):
        if tag(sym)!='symbol':continue
        ref=next(x[2] for x in sym if tag(x)=='property' and x[1]=='Reference')
        if ref not in C or one(sym,'unit')[1]!=1:continue
        instance=one(one(one(sym,'instances'),'project'),'path')
        out[ref]=instance[1]+'/'+one(sym,'uuid')[1]
assert set(out)==set(C)
(HW/'validation/phase10/symbol-paths.json').write_text(json.dumps(out,indent=2)+'\n')
print('188 actual hierarchical symbol paths exported, using unit1 for multi-unit module')
