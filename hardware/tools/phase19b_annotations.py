"""Correct verified interface metadata/assembly warnings; no circuit guessing."""
from pathlib import Path
import json,hashlib
import sexpdata as sx
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19b'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
records={}
for name in ['storage','display','camera']:
    path=H/f'schematics/{name}.kicad_sch';d=sx.loads(path.read_text(encoding='utf8'));changes=[]
    for x in d:
        if tag(x)!='text':continue
        old=x[1]
        if name=='storage' and 'Verify GPIO39-48 IO-domain' in old:
            x[1]=old.replace('Verify GPIO39-48 IO-domain supply/firmware sequencing before enabling host signals. No 1.8V/UHS mode.',
                'POWER-UP BLOCKED: module VO4 defaults1.8V; SD pull-ups/card supply are3.3V.\nDo not attach/power a card until reset-domain isolation/power sequencing is approved. Firmware after boot alone is insufficient.\nDo not connect module LDO output pad66 directly to3.3V. No1.8V/UHS mode.')
        if name=='display':
            x[1]=old.replace('LANDSCAPE >=3.5 inch; touch optional.','LANDSCAPE >=3.5 inch; NON-TOUCH Rev1.').replace(
                'No touch endpoint required. Preserve shared I2C and control reservations.',
                'Touch-only GPIO12/13 and display I2C branch retired; shared camera/expansion bus retained elsewhere.')
        if name=='camera' and 'no camera sensor, flex or motor selected.' in old:
            x[1]=old.replace('PROVISIONAL - no camera sensor, flex or motor selected.',
                'SELECTED: Seeed114992267 IMX219-77 REPLACEMENT SENSOR MODULE, without driver/carrier board.\nSeeed explicitly says not directly connectable to the Raspberry Pi development board.\nRaw-module connector/power/clock and carrier choice need verification; do NOT assume a15-pin Pi CSI assembly.')
        if x[1]!=old:changes.append({'before':old,'after':x[1]})
    if changes:path.write_text(sx.dumps(d)+'\n',encoding='utf8')
    records[name]=changes
# The copied generic symbol had an obsolete case-sensitive filter and an empty
# default footprint. Correct both cache and library metadata for this exact MPN.
for path in [H/'schematics/storage.kicad_sch',H/'libraries/symbols/popcalc.kicad_sym']:
    d=sx.loads(path.read_text(encoding='utf8'))
    containers=[d]+[x for x in d if tag(x)=='lib_symbols']
    found=0
    for container in containers:
        for sym in container:
            if tag(sym)!='symbol' or str(sym[1]) not in ['MEM2085_00_115_00_A','popcalc:MEM2085_00_115_00_A']:continue
            for prop in sym:
                if tag(prop)=='property' and prop[1]=='Footprint':prop[2]='popcalc:MicroSD_GCT_MEM2085-00-115-00-A'
                if tag(prop)=='property' and prop[1]=='ki_fp_filters':prop[2]='MicroSD_GCT_MEM2085*'
            found+=1
    assert found==1;path.write_text(sx.dumps(d)+'\n',encoding='utf8')
(V/'annotation-changes.json').write_text(json.dumps(records,indent=2)+'\n')
print('Corrected selected-camera identity, non-touch notes, J5 library metadata; flagged SD reset-domain power-up blocker')
