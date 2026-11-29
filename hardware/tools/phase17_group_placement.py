"""Placement-first support refinement; PCB-only candidate and measurable net distances.

Run with KiCad Python. Canonical pose/module/keys stay untouched pending reviews.
Distances are pad-centre proxies, not parasitic or performance measurements.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json
import math
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
before=p.LoadBoard(str(HW/'popcalc.kicad_pcb'));board=p.LoadBoard(str(HW/'popcalc.kicad_pcb'))
assert board.GetCopperLayerCount()==4
fps={f.GetReference():f for f in board.GetFootprints()}
updates={'C1':(27.5,26.4,0),'C2':(26.8,29.2,0),'C8':(30.8,29.2,180),'R8':(33.3,26.7,0),
         'R9':(6.1,37.825,90),'R10':(34.9,41.175,270),
         'C18':(38.8,17.7,180),'C19':(33,17.7,0),'R41':(39,22.8,180),'R43':(33,22,0),
         'U6':(44.5,20,0),'C20':(47.2,17.7,180),'C21':(41.85,17.7,0),'R42':(47,22.8,180),'R44':(42.5,22.4,0)}
for ref,(x,y,rotation) in updates.items():
    f=fps[ref];assert f.IsFlipped();f.SetOrientationDegrees((180-rotation)%360)
    f.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)))
for track in list(board.GetTracks()):board.Delete(track)
for zone in list(board.Zones()):board.Delete(zone)
local_links=[('C2.1','U1.85',.4),('C2.2','U1.83',.4),('C8.1','U1.87',.2),
             ('C18.1','U5.1',.4),('C19.1','U5.6',.4),('C20.1','U6.1',.4),('C21.1','U6.6',.4),
             ('C1.1','C2.1',.6),('C1.2','C2.2',.4)]
def get_pad(spec):
    ref,pin=spec.split('.');return next(q for q in fps[ref].Pads() if q.GetNumber()==pin)
for a,c,width in local_links:
    pa,pc=get_pad(a),get_pad(c);assert pa.GetNetname()==pc.GetNetname()
    track=p.PCB_TRACK(board);track.SetStart(pa.GetPosition());track.SetEnd(pc.GetPosition())
    track.SetLayer(p.B_Cu);track.SetWidth(p.FromMM(width));track.SetNet(pa.GetNet());board.Add(track)
output=V/'main-grouped-placement.kicad_pcb';p.SaveBoard(str(output),board)
shutil.copy2(HW/'popcalc.kicad_pro',output.with_suffix('.kicad_pro'))
def distance(b,a,c):
    fs={f.GetReference():f for f in b.GetFootprints()}
    def pad(spec):
        ref,pin=spec.split('.');return next(q.GetPosition() for q in fs[ref].Pads() if q.GetNumber()==pin)
    x,y=pad(a),pad(c);return math.hypot(p.ToMM(x.x-y.x),p.ToMM(x.y-y.y))
pairs=[('C1.1','U1.86'),('C2.1','U1.85'),('C2.2','U1.83'),('C8.1','U1.87'),('R8.2','U1.87'),
       ('R9.2','U1.62'),('R10.2','U1.10'),('C18.1','U5.1'),('C19.1','U5.6'),('R41.1','U5.3'),
       ('R43.1','U5.6'),('R43.2','U5.5'),('C20.1','U6.1'),('C21.1','U6.6'),('R42.1','U6.3'),('R44.1','U6.6'),('R44.2','U6.5')]
metrics=[{'pads':[a,c],'before_mm':distance(before,a,c),'candidate_mm':distance(board,a,c)} for a,c in pairs]
report={'canonical_modified':False,'updates':updates,'pad_centre_distance_checks':metrics,'fixed_local_links':local_links,
        'sum_before_mm':sum(x['before_mm'] for x in metrics),'sum_candidate_mm':sum(x['candidate_mm'] for x in metrics),
        'method':'Same-net pad-centre straight-line distances; no claim of actual current-loop area, SI or measured performance.',
        'protected':'Module, test pads, fuse, all daughterboards and enclosure unchanged'}
(V/'grouped-placement-review.json').write_text(json.dumps(report,indent=2)+'\n')
print('Grouped placement candidate:',len(updates),'updates; proxy total',report['sum_before_mm'],'->',report['sum_candidate_mm'],'mm')
