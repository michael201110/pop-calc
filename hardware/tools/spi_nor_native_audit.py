"""Load the proposed land/actual board read-only with native KiCad Python."""
from pathlib import Path
import json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];V=R/'hardware/validation/storage-revision'
path=Path.home()/'AppData/Local/Programs/KiCad/10.0/share/kicad/footprints/Package_SON.pretty'
name='WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm'
fp=p.FootprintLoad(str(path),name);assert fp
pads={x.GetNumber():x for x in fp.Pads() if x.GetNumber()}
assert set(pads)==set(map(str,range(1,10)))
assert abs(p.ToMM(pads['9'].GetSize().x)-3.4)<1e-6
assert abs(p.ToMM(pads['9'].GetSize().y)-4.3)<1e-6
assert abs(p.ToMM(pads['2'].GetPosition().y-pads['1'].GetPosition().y)-1.27)<1e-6
board_path=R/'hardware/popcalc.kicad_pcb';before=hashlib.sha256(board_path.read_bytes()).hexdigest()
b=p.LoadBoard(str(board_path));assert b.GetCopperLayerCount()==2
assert not list(b.GetTracks()) and not list(b.Zones())
assert len(list(b.GetFootprints()))==150
assert hashlib.sha256(board_path.read_bytes()).hexdigest()==before
result=dict(status='PASS native land loading and pad/pitch/EP audit; assembly process unqualified',
            proposed_land='Package_SON:'+name,library_sha256=hashlib.sha256((path/(name+'.kicad_mod')).read_bytes()).hexdigest(),
            pads=sorted(pads),pitch_mm=1.27,EP_mm=[3.4,4.3],
            PCB_layers=2,PCB_footprints=150,PCB_tracks_vias=0,PCB_zones=0,
            PCB_sha256=before,PCB_saved=False)
(V/'native-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
