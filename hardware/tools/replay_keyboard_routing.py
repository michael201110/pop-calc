"""Reconstruct the accepted electrical route in a scratch file, never overwrite canonical.

The checked intermediate is preserved with the routing evidence. It derives from
the archived baseline + keyboard.ses, with width and dangling-via repairs.
"""
from pathlib import Path
import json
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/routing'
board=p.LoadBoard(str(V/'keyboard-candidate.kicad_pcb'))
net=board.FindNet('/KEY_COL5')
def point(x):return p.VECTOR2I(p.FromMM(x[0]),p.FromMM(x[1]))
def trace(a,b,layer):
    t=p.PCB_TRACK(board);t.SetStart(point(a));t.SetEnd(point(b));t.SetWidth(p.FromMM(.2));t.SetLayer(layer);t.SetNet(net);board.Add(t)
points=json.loads((V/'last-connection.json').read_text())
for a,b in zip(points,points[1:]):trace(a,b,p.In2_Cu)
via=p.PCB_VIA(board);via.SetPosition(point(points[0]));via.SetWidth(p.FromMM(.6));via.SetDrill(p.FromMM(.3))
via.SetViaType(p.VIATYPE_THROUGH);via.SetLayerPair(p.F_Cu,p.B_Cu);via.SetNet(net);board.Add(via)
trace([11.025,104.12],points[0],p.F_Cu)
p.SaveBoard(str(V/'keyboard-replayed.kicad_pcb'),board)
print('Scratch route reconstructed; run native DRC before any manual acceptance. Canonical not touched.')
