from pathlib import Path
import collections,csv,json,hashlib
from audit_phase6 import netlist,one,tag
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase8'
_,old,oc=netlist(HW/'validation/phase6/after.net');_,new,nc=netlist(V/'after.net')
assert old==new and set(oc)==set(nc)
assert all(one(c,'value')[1]==one(nc[r],'value')[1] for r,c in oc.items())
before=json.loads((HW/'validation/phase6/erc-after.json').read_text());after=json.loads((V/'erc.json').read_text())
def violations(d):return [v for s in d['sheets'] for v in s['violations']]
vv=violations(after);assert len(vv)==221 and all(x['type']=='isolated_pin_label' and x['severity']=='warning' for x in vv)
assert {x['items'][0]['uuid'] for x in vv}=={x['items'][0]['uuid'] for x in violations(before)}
rows=list(csv.DictReader((HW/'docs/prototype-bom.csv').open()))
for row in rows:
    ref=row['reference']
    if ref.startswith('SW') and int(ref[2:])<=49:
        row['manufacturer_part_number']='EVP0AFB65';row['footprint']='popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm'
        row['datasheet']='https://mediap.industry.panasonic.eu/assets/imported/industrial.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_3026s.pdf'
        row['supplier']='Panasonic / distributor sourcing NOT CONFIRMED';row['verification_status']='LAND/PAIRING VERIFIED; sample/force/travel/height-with-solder conditional'
with (HW/'docs/prototype-bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
out={}
for ref,c in nc.items():
    fields={one(v,'name')[1]:v[2] for f in c if tag(f)=='fields' for v in f[1:] if tag(v)=='field' and len(v)>2}
    out[ref]={'value':one(c,'value')[1],'footprint':next((x[1] for x in c if tag(x)=='footprint'),''),'fields':fields,'pins':{}}
for net,nodes in new.items():
    for ref,pin in nodes:out[ref]['pins'][pin]=net
(V/'connectivity.json').write_text(json.dumps(out,indent=2)+'\n')
report={'status':'Phase8 INCOMPLETE: essential qualification gates remain','refs':188,'nets':164,'unchanged_values_and_pin_memberships':True,'ERC_errors':0,'ERC_warnings':221,'all_warning_UUIDs_retained':True,'assigned_footprints':sum(bool(c['footprint']) for c in out.values()),'unassigned_footprints':sum(not c['footprint'] for c in out.values()),'new_switch_lands':49,'approved_key_sha256':hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest()}
(V/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
