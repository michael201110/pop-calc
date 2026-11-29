"""Read saved main copper, plane connectivity and route limits with KiCad Python."""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import collections
import json
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
board=p.LoadBoard(str(HW/'popcalc.kicad_pcb'))
tracks=[t for t in board.GetTracks() if t.GetClass()=='PCB_TRACK']
assert all(t.GetWidth()>=p.FromMM(.2) for t in tracks)
assert board.GetCopperLayerCount()==4
assert all(t.GetLayer() in (p.B_Cu,p.F_Cu) for t in tracks)
for t in tracks:
    assert not any(s in t.GetNetname() for s in ('/DSI_','/CSI_','/RF_','/USB_FS_','/SD_'))
planes=[]
for zone in board.Zones():
    layer=zone.GetLayer();zone.CalculateFilledArea()
    assert zone.IsFilled() and zone.GetFilledPolysList(layer).OutlineCount()==1
    planes.append({'net':zone.GetNetname(),'layer':board.GetLayerName(layer),
                   'filled_islands':zone.GetFilledPolysList(layer).OutlineCount(),
                   'filled_area_mm2':zone.GetFilledArea()/1e12})
assert {(r['net'],r['layer']) for r in planes}=={('GND','In1.Cu'),('+3V3','In2.Cu')}
report={'copper_layers':board.GetCopperLayerCount(),'track_segments':len(tracks),'through_vias':sum(t.GetClass()=='PCB_VIA' for t in board.GetTracks()),
        'minimum_track_width_mm':min(p.ToMM(t.GetWidth()) for t in tracks),
        'track_layers':dict(collections.Counter(board.GetLayerName(t.GetLayer()) for t in tracks)),
        'track_length_mm':sum(p.ToMM(t.GetLength()) for t in tracks),'planes':planes,
        'unqualified_high_speed_routes_created':False,
        'power_limit':'0.20/0.40 mm local support necks and allocated planes are not a validated full-load regulator/charger/pack path; current/thermal/fabricator/RF review open.'}
(V/'copper-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
