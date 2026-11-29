"""Rebuild grouped FOUR-layer candidate from saved SES; never overwrite canonical."""
from pathlib import Path
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
board=p.LoadBoard(str(V/'main-grouped-four-plane.kicad_pcb'))
assert p.ImportSpecctraSES(board,str(V/'main-grouped-four.ses'))
width_repairs=0;edge_repairs=0
for track in board.GetTracks():
    if track.GetClass()!='PCB_TRACK':continue
    if track.GetWidth()<p.FromMM(.2):track.SetWidth(p.FromMM(.2));width_repairs+=1
    if track.GetNetname()=='/Display and touch/LCD_3V3' and track.GetLayer()==p.B_Cu:
        for getter,setter in [(track.GetStart,track.SetStart),(track.GetEnd,track.SetEnd)]:
            point=getter()
            if 48.43<p.ToMM(point.x)<48.57:
                point.x=p.FromMM(48.3);setter(point);edge_repairs+=1
    if track.GetNetname()=='/KEY_COL3' and track.GetLayer()==p.B_Cu:
        for getter,setter in [(track.GetStart,track.SetStart),(track.GetEnd,track.SetEnd)]:
            point=getter()
            if abs(p.ToMM(point.x)-32.4992)<.0001 and abs(p.ToMM(point.y)-52)<.0001:
                point.x=p.FromMM(32.35);setter(point)
board.BuildConnectivity();p.ZONE_FILLER(board).Fill(board.Zones())
out=V/'main-grouped-four-replayed.kicad_pcb';p.SaveBoard(str(out),board)
shutil.copy2(HW/'popcalc.kicad_pro',out.with_suffix('.kicad_pro'))
(V/'grouped-replay-repairs.json').write_text(json.dumps({'width_repairs':width_repairs,'edge_endpoints':edge_repairs,'canonical_modified':False},indent=2)+'\n')
print('Grouped four-layer scratch candidate reconstructed; native DRC required')
