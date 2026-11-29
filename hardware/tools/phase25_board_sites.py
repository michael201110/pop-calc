from pathlib import Path
import json
R=Path(__file__).resolve().parents[2]
def fps(v):
 if isinstance(v,dict):
  if 'reference' in v and 'x_mm' in v:yield v
  for a in v.values():yield from fps(a)
 elif isinstance(v,list):
  for a in v:yield from fps(a)
all_fp=list(fps(json.loads((R/'hardware/rev1/board-contract.json').read_text())))
sites=[]
for f in all_fp:
 q=dict(f);q['device_x_mm']=f['x_mm']-50.3;q['device_y_mm']=f['y_mm']-9.33;sites.append(q)
p=R/'hardware/mechanical/fusion360/Phase25Calculator/reports/PCB-footprint-sites.json';p.write_text(json.dumps(sites,indent=2))
for f in sites:
 if f['reference'].startswith(('U','J','L','SW5')):print(f)
