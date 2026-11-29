"""Reconstruct the reviewed Phase17 support route in scratch; never accept automatically.

Uses the preserved plane candidate and actual router SES, not an invented netlist.
Run with KiCad Python, then run native DRC on the replayed output.
"""
from pathlib import Path
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
board=p.LoadBoard(str(V/'main-plane-candidate.kicad_pcb'))
assert p.ImportSpecctraSES(board,str(V/'main-support.ses'))
width_repairs=0;edge_repairs=0
for track in board.GetTracks():
    if track.GetClass()!='PCB_TRACK':continue
    if track.GetWidth()<p.FromMM(.2):
        track.SetWidth(p.FromMM(.2));width_repairs+=1
    # Pull the connected three-vertex camera-domain route away from the notch.
    # Move both ends of every affected segment to preserve endpoint equality.
    if track.GetLayer()==p.In3_Cu and track.GetNetname()=='/Retractable camera/CAM_3V3':
        for getter,setter in [(track.GetStart,track.SetStart),(track.GetEnd,track.SetEnd)]:
            point=getter()
            if abs(p.ToMM(point.x)-48.4396)<.001:
                point.x=p.FromMM(48.3);setter(point);edge_repairs+=1
board.BuildConnectivity();p.ZONE_FILLER(board).Fill(board.Zones())
output=V/'main-replayed.kicad_pcb'
p.SaveBoard(str(output),board)
shutil.copy2(V/'main-plane-candidate.kicad_pro',output.with_suffix('.kicad_pro'))
(V/'replay-repairs.json').write_text(json.dumps({'width_repairs':width_repairs,'edge_endpoint_repairs':edge_repairs,
    'native_DRC_required':True,'canonical_modified':False},indent=2)+'\n')
print('Scratch route:',output,'width repairs:',width_repairs,'edge endpoint repairs:',edge_repairs)
