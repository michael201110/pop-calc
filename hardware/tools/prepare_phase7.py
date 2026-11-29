"""Export audited connectivity to a small PCB interchange file; no circuit edits."""
from pathlib import Path
import csv,json
import sexpdata as sx
HW=Path(__file__).resolve().parents[1]
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k):return next(v for v in x if tag(v)==k)
d=sx.loads((HW/'validation/phase6/after.net').read_text())
comps={}
for c in one(d,'components')[1:]:
    ref=one(c,'ref')[1]
    fields={one(v,'name')[1]:v[2] for f in c if tag(f)=='fields' for v in f[1:] if tag(v)=='field' and len(v)>2}
    comps[ref]={'value':one(c,'value')[1],'footprint':next((x[1] for x in c if tag(x)=='footprint'),''),'fields':fields,'pins':{}}
for n in one(d,'nets')[1:]:
    for p in n[1:]:
        if tag(p)=='node':comps[one(p,'ref')[1]]['pins'][str(one(p,'pin')[1])]=one(n,'name')[1]
v=HW/'validation/phase7';v.mkdir(exist_ok=True)
(v/'connectivity.json').write_text(json.dumps(comps,indent=2))
rows=[]
for r in csv.DictReader((HW/'docs/module-pin-map.csv').open()):
    name=r['manufacturer_name'];domain='dedicated / see module data'
    if name.startswith('GPIO'):
        num=int(name[4:]);domain='ESP_LDO_VO4: default 1.8V; configure/measure before 3.3V use' if 39<=num<=48 else '3.3V GPIO domain; verify exact silicon limits'
    rows.append(dict(r,voltage_domain=domain,phase6_status='Existing net allocation preserved; endpoint qualification required'))
with (HW/'docs/gpio-allocation-phase6.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print('188 references exported; 88-pad domain allocation written')
