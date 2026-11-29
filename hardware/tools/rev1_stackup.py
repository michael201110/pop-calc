"""Encode a PROVISIONAL 1.6 mm stack; not a fabricator/impedance qualification.

Solder masks are explicitly included in this candidate's thickness budget.
No Dk, impedance widths or factory capability is invented.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json
import hashlib

HW=Path(__file__).resolve().parents[1]
rows={}
for name,file in [('main','popcalc.kicad_pcb'),*[(n,f'pcb/popcalc-{n}.kicad_pcb') for n in ('keyboard','usb','service')]]:
    path=HW/file;text=path.read_text(encoding='utf8')
    count=6 if name=='main' else 4
    layers=['F.Cu',*[f'In{i}.Cu' for i in range(1,count-1)],'B.Cu']
    dielectrics=[.12,.22,.69,.22,.12] if count==6 else [.18,1.08,.18]
    stack=[('F.Mask','Top Solder Mask',.01)]
    for i,layer in enumerate(layers):
        stack.append((layer,'copper',.035))
        if i<len(dielectrics):stack.append((f'dielectric {i+1}','core' if i==len(dielectrics)//2 else 'prepreg',dielectrics[i]))
    stack.append(('B.Mask','Bottom Solder Mask',.01))
    assert abs(sum(x[2] for x in stack)-1.6)<1e-9
    if '(stackup' not in text:
        block='\n\t\t(stackup\n'+''.join(f'\t\t\t(layer "{layer}" (type "{kind}") (thickness {value}))\n' for layer,kind,value in stack)+'\t\t)'
        text=text.replace('(setup','(setup'+block,1);path.write_text(text,encoding='utf8')
    rows[name]={'file':file,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'layers':stack,'total_mm':1.6,'status':'PROVISIONAL engineering allocation; no fab Dk/impedance/quote'}
(HW/'rev1/stackup.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Encoded four provisional stacks; 1.600 mm including assumed solder masks')
