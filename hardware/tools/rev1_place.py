"""Incremental candidate placement; no schematic values/nets or outlines change."""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json
import pcbnew as p
import phase7_boards as helpers

HW=Path(__file__).resolve().parents[1]
helpers.C=json.loads((HW/'rev1/connectivity.json').read_text())
placements={
    'main':[(f'TP{i+1}',35+5*i,59,0,True) for i in range(8)]+[('F1',60,48,0,True)],
    'usb':[('U3',57,168.5,0,False),('R6',37,166.5,0,False),('R7',37,170,0,False)]}
records=[]
for name,items in placements.items():
    path=HW/('popcalc.kicad_pcb' if name=='main' else 'pcb/popcalc-usb.kicad_pcb')
    board=p.LoadBoard(str(path));existing={f.GetReference() for f in board.GetFootprints()}
    # Empty saved daughters drop unused net definitions; restore only actual nets.
    for ref,*_ in items:
        for net in helpers.C[ref]['pins'].values():
            if not board.FindNet(net):board.Add(p.NETINFO_ITEM(board,net))
    for ref,x,y,angle,back in items:
        if ref not in existing:helpers.place(board,ref,x,y,angle,back)
        footprint=next(f for f in board.GetFootprints() if f.GetReference()==ref)
        for pad in footprint.Pads():pad.SetNet(board.FindNet(helpers.C[ref]['pins'][pad.GetNumber()]))
        records.append({'reference':ref,'board':name,'x_mm':x,'y_mm':y,'back':back,
                        'status':'electrically mapped candidate placement; final assembly/height/procurement pending'})
    p.SaveBoard(str(path),board)
(HW/'rev1/placement-delta.json').write_text(json.dumps(records,indent=2)+'\n')
print('Placed TP1–8, F1, USB ESD U3 and CC Rd R6/R7; no unselected connector lands')
