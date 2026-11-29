"""Retire demonstrably obsolete touch-only reservations for non-touch Rev1.

No GPIO is reassigned and no PCB source is modified.
"""
from pathlib import Path
import copy,csv,json,hashlib,uuid
import sexpdata as sx

H=Path(__file__).resolve().parents[1];V=H/'validation/phase19b'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(y for y in x if tag(y)==k)
touch={'TOUCH_INT_N','TOUCH_RST_N'};log={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pcb=sha(H/'popcalc.kicad_pcb')
def at(obj):return one(obj,'at')[1:3]
def remove_branch(data,names,scope='leaf'):
    removed=[]
    labels=[x for x in data if tag(x) in ['label','hierarchical_label'] and x[1] in names]
    points=[at(x) for x in labels]
    wires=[x for x in data if tag(x)=='wire' and any(z[1:3] in points for z in one(x,'pts')[1:])]
    for x in labels+wires:
        if x in data:data.remove(x);removed.append(x)
    return removed
for name in ['processor','display','popcalc']:
    path=H/('popcalc.kicad_sch' if name=='popcalc' else f'schematics/{name}.kicad_sch')
    data=sx.loads(path.read_text(encoding='utf8'));before=copy.deepcopy(data);added=[]
    removed=remove_branch(data,touch|({'CTRL_SDA','CTRL_SCL'} if name=='display' else set()))
    if name=='popcalc':
        for sheet in [x for x in data if tag(x)=='sheet']:
            props={x[1]:x[2] for x in sheet if tag(x)=='property'}
            for pin in list(sheet):
                if tag(pin)!='pin':continue
                obsolete=pin[1] in touch or (props['Sheetname']=='Display and touch' and pin[1] in ['CTRL_SDA','CTRL_SCL'])
                if not obsolete:continue
                if pin[1] not in touch:
                    wires=[x for x in data if tag(x)=='wire' and at(pin) in [z[1:3] for z in one(x,'pts')[1:]]]
                    assert len(wires)==1
                    points=[z[1:3] for z in one(wires[0],'pts')[1:]]
                    labels=[x for x in data if tag(x)=='label' and at(x) in points]
                    assert len(labels)==1
                    for x in wires+labels:data.remove(x);removed.append(x)
                sheet.remove(pin)
    if name=='processor':
        libs=one(data,'lib_symbols')
        target=next(x for x in data if tag(x)=='symbol' and any(tag(v)=='property' and v[1]=='Reference' and v[2]=='U1' for v in x) and one(x,'unit')[1]==2)
        lib=next(x for x in libs if tag(x)=='symbol' and x[1]==one(target,'lib_id')[1]);centre=at(target)
        assert one(target,'at')[3]==0
        for sub in lib:
            if tag(sub)!='symbol':continue
            for pin in sub:
                if tag(pin)=='pin' and one(pin,'number')[1] in ['27','28']:
                    pos=one(pin,'at')[1:3];x=round(centre[0]+pos[0],4);y=round(centre[1]-pos[1],4)
                    marker=sx.loads(f'(no_connect (at {x} {y}) (uuid "{uuid.uuid4()}"))');data.append(marker);added.append(marker)
        assert len(added)==2
    assert data!=before
    path.write_text(sx.dumps(data)+'\n',encoding='utf8')
    log[name]={'removed':[sx.dumps(x) for x in removed],'added':[sx.dumps(x) for x in added],
        'sha256':sha(path),'reason':'Non-touch Rev1: remove touch-only branches; no repurposing of GPIO12/13'}
# U1 pin/node metadata: deliberately unused, not assigned to another function.
for name in ['module-pin-map.csv','gpio-allocation-phase8.csv']:
    path=H/'docs'/name
    with path.open(encoding='utf8',newline='') as f:reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
    for row in rows:
        if row['module_pad'] in ['27','28']:
            row['net_or_external_NC']='NC - non-touch Rev1; GPIO intentionally unused'
            if 'phase6_status' in row:row['phase6_status']='Phase19B obsolete touch-only reservation removed; GPIO not repurposed'
            if 'firmware_status' in row:row['firmware_status']='Unused; no active firmware touch driver found'
    with path.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
path=H/'docs/gpio-plan.json';plan=json.loads(path.read_text());assert plan.pop('GPIO12')=='TOUCH_INT_N';assert plan.pop('GPIO13')=='TOUCH_RST_N';path.write_text(json.dumps(plan,indent=2)+'\n')
assert sha(H/'popcalc.kicad_pcb')==pcb
(V/'touch-change.json').write_text(json.dumps({'changes':log,'PCB_sha256':pcb,
    'intentional_NC_nodes':[['U1','27'],['U1','28']],
    'removed_display_control_bus_branch_only':True,'processor_pin_reassignments':0},indent=2)+'\n')
print('Retired obsolete touch-only GPIO/ports and display I2C branch; shared bus retained; PCB untouched')
