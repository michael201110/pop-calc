"""Reflect the reviewed U4 assignment in source-derived hardware indexes only."""
from pathlib import Path
import csv,json,sexpdata as sx
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19c'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
d=sx.loads((V/'final.net').read_text(encoding='utf8'));index=json.loads((H/'rev1/connectivity.json').read_text())
fp='popcalc:Texas_RNM0015A_TPS63070_2.5x3mm'
for c in one(d,'components')[1:]:
    ref=one(c,'ref')[1];actual=next((z[1] for z in c if tag(z)=='footprint'),'')
    assert actual==(fp if ref=='U4' else index[ref]['footprint'])
index['U4']['footprint']=fp;index['U4']['fields']['Footprint']=fp
(H/'rev1/connectivity.json').write_text(json.dumps(index,indent=2)+'\n')
def update(file,fn):
    with file.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);fields=r.fieldnames;rows=list(r)
    for row in rows:fn(row)
    with file.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
    return rows,fields
def reference(row):
    if row['reference']=='U4':row['footprint']=fp;row['qualification']='Selected TI RNM15 lands transcribed;0.15mm local spacing requires fabricator/rule review; unplaced by user instruction'
rows,fields=update(H/'rev1/reference-reconciliation.csv',reference)
with (H/'rev1/unassigned-footprints.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fields);w.writeheader();w.writerows(row for row in rows if not row['footprint'])
def bom(row):
    if row['reference']=='U4':
        row['footprint']=fp;row['verification_status']='Selected part; TI4222000/B mixed copper/mask/paste transcribed;0.15mm Cu spacing needs explicit fabrication/layout approval; not physically qualified'
for p in [H/'rev1/bom.csv',H/'docs/prototype-bom.csv']:update(p,bom)
with (V/'footprint-register.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f);w.writerow(['reference','component','selected_part','status','remaining_evidence'])
    w.writerow(['U4','buck-boost','TPS63070RNMR','Completed geometry and assignment; conditional layout/assembly','0.15mm copper clearance and mask/stencil capability; physical thermal/solder review'])
    for row in rows:
        if not row['footprint']:w.writerow([row['reference'],row['value'],'Not selected','Pending exact part and mechanical data','Manufacturer land pattern, polarity/mating, height/access; do not assign arbitrary generic package'])
print('U4 indexes/BOM updated;190 assigned and10 unassigned; no PCB changes.')
