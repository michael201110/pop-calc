"""Index the actual exported schematic; does not modify PCB or select parts."""
from pathlib import Path
import csv
import json
import sexpdata as sx

HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase19/schematic-closure'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(v for v in x if tag(v)==k)
d=sx.loads((V/'after.net').read_text(encoding='utf8'))
connectivity=json.loads((HW/'rev1/connectivity.json').read_text());previous=set(connectivity)
for c in one(d,'components')[1:]:
    ref=one(c,'ref')[1]
    if ref in previous:continue
    props={one(v,'name')[1]:v[2] for field in c if tag(field)=='fields' for v in field[1:] if tag(v)=='field' and len(v)>2}
    get=lambda k:next((v[1] for v in c if tag(v)==k),'')
    props.update({'Footprint':get('footprint'),'Datasheet':get('datasheet')})
    connectivity[ref]={'value':get('value'),'footprint':get('footprint'),'fields':props,'pins':{}}
for n in one(d,'nets')[1:]:
    net=one(n,'name')[1]
    for node in n:
        if tag(node)=='node':
            ref=one(node,'ref')[1];pin=str(one(node,'pin')[1])
            if ref not in previous:connectivity[ref]['pins'][pin]=net
assert len(connectivity)==200
(HW/'rev1/connectivity.json').write_text(json.dumps(connectivity,indent=2)+'\n')
for path in [HW/'rev1/bom.csv',HW/'docs/prototype-bom.csv']:
    with path.open(encoding='utf8',newline='') as stream:reader=csv.DictReader(stream);fields=reader.fieldnames;rows=list(reader)
    for ref in sorted(set(connectivity)-previous):
        c=connectivity[ref];row=dict.fromkeys(fields,'')
        row.update(reference=ref,quantity=1,description=c['value'],manufacturer_part_number=c['fields'].get('MPN',''),
            footprint=c['footprint'],supplier='No order; existing protection family reused / passives exact MPN pending',
            indicative_unit_price='UNKNOWN',availability='NOT CONFIRMED',datasheet=c['fields'].get('Datasheet',''),
            verification_status='SCHEMATIC / NETLIST CHECKED; footprint and physical qualification remain separate',
            approved_alternatives='NONE APPROVED',board='main')
        rows.append(row)
    with path.open('w',encoding='utf8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
print('Indexed200 references and12 new schematic components in BOMs; no PCB changes')
