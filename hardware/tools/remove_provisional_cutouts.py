"""KiCad Python: remove provisional PCB cutouts only; preserve placement and nets."""
from pathlib import Path
import hashlib
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1]
S=HW/'rev1/phase17/single-board'
source=HW/'popcalc.kicad_pcb'
checkpoint=S/'before-rectangular-outline'
assert not checkpoint.exists(), 'Do not overwrite the outline checkpoint'
checkpoint.mkdir()
shutil.copy2(source,checkpoint/source.name)
shutil.copy2(HW/'rev1/board-contract.json',checkpoint/'board-contract.json')
board=p.LoadBoard(str(source))
def fingerprint(b):
    return {f.GetReference():[f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),
        f.GetPath().AsString(),sorted([q.GetNumber(),q.GetNetname(),q.GetPosition().x,q.GetPosition().y] for q in f.Pads())]
        for f in b.GetFootprints()}
before=fingerprint(board)
points=[pt for x in board.GetDrawings() if x.GetLayer()==p.Edge_Cuts for pt in [x.GetStart(),x.GetEnd()]]
x0=min(pt.x for pt in points);x1=max(pt.x for pt in points)
y0=min(pt.y for pt in points);y1=max(pt.y for pt in points)
assert not list(board.GetTracks()) and board.GetCopperLayerCount()==2
assert not [z for z in board.Zones() if not z.GetIsRuleArea()]
for item in list(board.GetDrawings()):
    if item.GetLayer()==p.Edge_Cuts:board.Delete(item)
outline=[[p.ToMM(x0),p.ToMM(y0)],[p.ToMM(x1),p.ToMM(y0)],
         [p.ToMM(x1),p.ToMM(y1)],[p.ToMM(x0),p.ToMM(y1)]]
for start,end in zip(outline,outline[1:]+outline[:1]):
    edge=p.PCB_SHAPE(board);edge.SetShape(p.SHAPE_T_SEGMENT);edge.SetLayer(p.Edge_Cuts)
    edge.SetStart(p.VECTOR2I(p.FromMM(start[0]),p.FromMM(start[1])))
    edge.SetEnd(p.VECTOR2I(p.FromMM(end[0]),p.FromMM(end[1])))
    edge.SetWidth(p.FromMM(.05));board.Add(edge)
p.SaveBoard(str(source),board)
saved=p.LoadBoard(str(source));assert fingerprint(saved)==before
assert len([x for x in saved.GetDrawings() if x.GetLayer()==p.Edge_Cuts])==4
assert source.read_text(encoding='utf8').count('(keepout')==49
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
(S/'outline.json').write_text(json.dumps({'outline':outline,'width_mm':85,'height_mm':163.5,
    'reason':'User requests removal of provisional cutouts until retractable camera module is designed',
    'layout_translation_mm':[p.ToMM(x0)-5,p.ToMM(y0)-14],
    'mechanical_fit_verified':False,'footprints_preserved':150,'tracks_vias_fills':0,
    'before_sha256':sha(checkpoint/source.name),'pcb_sha256':sha(source)},indent=2)+'\n')
print('Rectangular outline saved; all150 footprints/positions/sides/paths/pad nets unchanged; no tracks/fills')
