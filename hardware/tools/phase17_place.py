"""Incremental, mechanically bounded main support placement; no schematic changes.

Candidate output only. Canonical acceptance follows native pad/net and DRC checks.
"""
from pathlib import Path
import json
import shutil
import pcbnew as p
import phase7_boards as helpers

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17';V.mkdir(exist_ok=True)
helpers.C=json.loads((HW/'rev1/connectivity.json').read_text())
placements=[
 ('C1',28,24.5,0,1.8),('C2',28,27.2,0,1.0),('C8',32.5,27.5,0,1.0),
 ('R8',33,24.5,0,1.0),('R9',8,28,90,1.0),('R10',36.5,27.5,0,1.0),
 ('Q1',10,20,0,1.5),('Q2',15,20,0,1.5),('Q3',20,20,0,1.5),
 ('R39',8,25,0,1.0),('R4',12,25,0,1.0),('R5',16,25,0,1.0),
 ('R45',20,25,0,1.0),('C6',24,25,0,1.0),('R40',24,20,90,1.0),
 ('U5',36,20,0,1.5),('C18',33,18,0,1.0),('C19',39,18,0,1.0),
 ('R41',33,22,0,1.0),('R43',39,22.8,0,1.0),
 ('U6',43,20,0,1.5),('C20',40,15.8,0,1.0),('C21',46,18,0,1.0),
 ('R42',46,22.8,0,1.0),('R44',42,25.6,0,1.0),
 ('R36',43,28,0,1.0),('R37',46.5,28,0,1.0),
 *[(f'R{20+i}',x,60,90,1.0) for i,x in enumerate([8,11.5,15,18.5,22,25.5,29])]]
board=p.LoadBoard(str(HW/'popcalc.kicad_pcb'));refs={f.GetReference() for f in board.GetFootprints()}
assert not (refs & {x[0] for x in placements}), 'Do not duplicate or overwrite previous placement work'
records=[]
for ref,x,y,rotation,height in placements:
    for net in helpers.C[ref]['pins'].values():
        if not board.FindNet(net):board.Add(p.NETINFO_ITEM(board,net))
    footprint=helpers.place(board,ref,x,y,rotation,True)
    records.append({'reference':ref,'x_mm':x,'y_mm':y,'rotation':rotation,'side':'rear',
                    'height_allocation_mm':height,'height_qualification':'conservative allocation; exact passive MPN/mounted-height qualification pending'})
candidate=V/'main-candidate.kicad_pcb';p.SaveBoard(str(candidate),board)
shutil.copy2(HW/'popcalc.kicad_pro',V/'main-candidate.kicad_pro')
(V/'fp-lib-table').write_text('(fp_lib_table (version 7)(lib (name "popcalc")(type "KiCad")(uri "${KIPRJMOD}/../../libraries/footprints/popcalc.pretty")(options "")(descr "Source-derived project lands")))\n')
(V/'placement.json').write_text(json.dumps(records,indent=2)+'\n')
print('Candidate:',len(records),'additional support components, all on main rear')
