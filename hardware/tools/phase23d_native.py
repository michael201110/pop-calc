"""Read-only native footprint checks; never save production PCB."""
from pathlib import Path
import json,hashlib,pcbnew as p
H=Path(__file__).resolve().parents[1];V=H/'validation/phase23d'
K=Path(r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints')
f=p.FootprintLoad(str(K/'Connector_FFC-FPC.pretty'),'Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal')
pads={str(i):next(x for x in f.Pads() if x.GetNumber()==str(i)) for i in range(1,21)}
assert len([x for x in f.Pads() if x.GetNumber()=='MP'])==2
for i in range(1,20):assert abs(p.ToMM(pads[str(i+1)].GetPosition().x-pads[str(i)].GetPosition().x)-.5)<1e-8
sot=p.FootprintLoad(str(K/'Package_TO_SOT_SMD.pretty'),'SOT-23-6');assert {x.GetNumber() for x in sot.Pads()}=={str(i) for i in range(1,7)}
b=H/'popcalc.kicad_pcb';before=hashlib.sha256(b.read_bytes()).hexdigest();board=p.LoadBoard(str(b))
assert board.GetCopperLayerCount()==4 and not list(board.GetTracks()) and not list(board.Zones())
assert before==hashlib.sha256(b.read_bytes()).hexdigest()=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
result=dict(result='PASS',connector_contacts=20,connector_mounting_lands=2,contact_pitch_mm=.5,DBV_land_pads=6,production_PCB_sha256=before,copper_layers=4,tracks_vias=0,board_zones=0,tail_mating_and_driver_qualification=False)
(V/'native-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
