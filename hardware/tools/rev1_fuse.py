"""Assign documented 451/453 lands; do not place/route the over-height fuse."""
from pathlib import Path
import csv
import json
import sexpdata as sx
import copy
import hashlib
HW=Path(__file__).resolve().parents[1]
path=HW/'schematics/power.kicad_sch';data=sx.loads(path.read_text(encoding='utf8'))
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
changed=0
for sym in data:
    if tag(sym)!='symbol':continue
    props={x[1]:x for x in sym if tag(x)=='property'}
    if props.get('Reference',[None,None,None])[2]=='F1':
        props['Footprint'][2]='Fuse:Fuse_Littelfuse-NANO2-451_453';changed+=1
assert changed==1
baseline=sx.loads((HW/'rev1/validation/baseline/preserved/schematics/power.kicad_sch').read_text(encoding='utf8'))
expected=copy.deepcopy(baseline)
for sym in expected:
    if tag(sym)=='symbol':
        props={x[1]:x for x in sym if tag(x)=='property'}
        if props.get('Reference',[None,None,None])[2]=='F1':props['Footprint'][2]='Fuse:Fuse_Littelfuse-NANO2-451_453'
assert data==expected,'Unexpected schematic change beyond the F1 footprint property'
path.write_text(sx.dumps(data)+'\n',encoding='utf8')
c=json.loads((HW/'validation/phase8/connectivity.json').read_text())
c['F1']['footprint']='Fuse:Fuse_Littelfuse-NANO2-451_453';c['F1']['fields']['Footprint']=c['F1']['footprint']
(HW/'rev1/connectivity.json').write_text(json.dumps(c,indent=2)+'\n')
rows=list(csv.DictReader((HW/'docs/prototype-bom.csv').open(encoding='utf8')))
for row in rows:
    if row['reference']=='F1':row.update(footprint=c['F1']['footprint'],verification_status='LAND VERIFIED documentary; 2.94 mm max before solder; Rev1 separate 3.1 mm height allocation; load/pack coordination unqualified')
with (HW/'docs/prototype-bom.csv').open('w',newline='',encoding='utf8') as stream:
    writer=csv.DictWriter(stream,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
(HW/'rev1/sources/fuse-land-review.json').write_text(json.dumps({
    'part':'045102.5MRL','footprint':c['F1']['footprint'],
    'schematic_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
    'semantic_comparison':'All schematic AST content equals preserved baseline except F1 Footprint property',
    'source':'https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1',
    'land_mm':[1.96,3.15],'pad_centres_x_mm':[-2.455,2.455],
    'body_mm':[6.10,2.69,2.69],'tolerance_mm':[.20,.25,.25],
    'polarity':'Nonpolar; pads 1/2 match existing two-pin fuse symbol',
    'source_rounding':'6.86 mm drawn overall vs 6.87 mm sum of independently rounded 1.96+2.95+1.96; existing KiCad library retains pad and gap dimensions',
    'status':'Land verified; separate main placement uses 3.1 mm conservative mounted allocation; fuse/load/pack coordination, actual solder height and sourcing remain unqualified',
    'download':'Direct PDF request HTTP 403; official indexed document and installed source-linked footprint reviewed'
},indent=2)+'\n')
print('Assigned F1 land without electrical/value changes; electrical protection and actual height remain qualification gates')
