"""System Python: derive all legal footprint paths from the actual single netlist."""
from pathlib import Path
import json
import sexpdata as sx

HW=Path(__file__).resolve().parents[1]
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
root=sx.loads((HW/'popcalc.kicad_sch').read_text(encoding='utf8'));root_id=one(root,'uuid')[1]
netlist=sx.loads((HW/'rev1/validation/current.net').read_text(encoding='utf8'));bindings={}
for component in one(netlist,'components')[1:]:
    ref=one(component,'ref')[1];sheet=one(one(component,'sheetpath'),'tstamps')[1]
    bindings[ref]=['/'+root_id+sheet+symbol for symbol in one(component,'tstamps')[1:]]
assert len(bindings)==188
(HW/'rev1/phase17/single-board/schematic-bindings.json').write_text(json.dumps(bindings,indent=2)+'\n')
print('188 component paths derived; multi-unit symbols retain all legal unit UUIDs')
