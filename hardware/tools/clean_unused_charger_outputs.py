"""Mark only the charger's two genuinely unconsumed status outputs NC.

Does not hide ERC categories or disconnect reserved peripheral interfaces.
"""
from pathlib import Path
import copy
import hashlib
import json
import shutil
import uuid
import sexpdata as sx

HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase19/erc-cleanup'
assert not V.exists(),'Do not overwrite the ERC cleanup baseline'
V.mkdir()
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(v for v in x if tag(v)==k)
path=HW/'schematics/power.kicad_sch';shutil.copy2(path,V/'power-before.kicad_sch')
shutil.copy2(HW/'rev1/validation/current.net',V/'before.net')
shutil.copy2(HW/'rev1/validation/erc.json',V/'erc-before.json')
shutil.copy2(HW/'popcalc.kicad_pro',V/'project-before.kicad_pro')
pcb_hash=hashlib.sha256((HW/'popcalc.kicad_pcb').read_bytes()).hexdigest()
data=sx.loads(path.read_text(encoding='utf8'));before=copy.deepcopy(data)
labels=[x for x in data if tag(x)=='label' and x[1] in ['CHG_PGOOD_N','CHG_STATUS_N']]
assert len(labels)==2
removed=[];added=[];pins=[]
for label in labels:
    at=one(label,'at')[1:3]
    wires=[x for x in data if tag(x)=='wire' and at in [z[1:3] for z in one(x,'pts')[1:]]]
    assert len(wires)==1
    wire=wires[0];ends=[z[1:3] for z in one(wire,'pts')[1:]];pin=next(pt for pt in ends if pt!=at)
    # Manufacturer pin7 PGOOD and pin9 CHG on the existing U2 placement.
    assert pin in [[124.46,88.9],[124.46,91.44]],pin
    marker=sx.loads(f'(no_connect (at {pin[0]} {pin[1]}) (uuid "{uuid.uuid4()}"))')
    for item in [label,wire]:data.remove(item);removed.append(item)
    data.append(marker);added.append(marker);pins.append({'label_removed':label[1],'pin':7 if pin[1]==88.9 else 9,'xy_mm':pin})
note=sx.loads(f'(text "U2 PGOOD7 and CHG9 are intentionally unused open-drain status outputs. Explicit NC markers; no status telemetry fitted. Charge-enable/default-disable circuitry is unchanged." (at 25.4 400.05 0) (effects (font (size 1.0 1.0)) (justify left top)) (uuid "{uuid.uuid4()}"))')
data.append(note);added.append(note)
expected=copy.deepcopy(before)
for item in removed:expected.remove(item)
expected.extend(added);assert data==expected
path.write_text(sx.dumps(data)+'\n',encoding='utf8')
assert hashlib.sha256((HW/'popcalc.kicad_pcb').read_bytes()).hexdigest()==pcb_hash
(V/'change.json').write_text(json.dumps({'pins':pins,'removed_objects':[sx.dumps(x) for x in removed],
    'added_objects':[sx.dumps(x) for x in added],'pcb_sha256':pcb_hash,
    'before_power_sha256':hashlib.sha256((V/'power-before.kicad_sch').read_bytes()).hexdigest(),
    'project_settings_changed':False,'intent':'Unused open-drain outputs explicitly NC; no feature endpoint fabricated'},indent=2)+'\n')
print('Only U2 unused PGOOD7 / CHG9 now explicit NC; no ERC settings or PCB edits')
