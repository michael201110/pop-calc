"""Read-only KiCad native land/board checks for the separate Phase23B proposal."""
from pathlib import Path
import json,hashlib,pcbnew as p
H=Path(__file__).resolve().parents[1];V=H/'validation/phase23b';P=H/'rev1/proposals/phase23b'
K=Path(r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints')
name='W25Q512JV_E_8x6_P1.27_EP3.4x4.3_Review'
a=p.FootprintLoad(str(P/'phase23b.pretty'),name)
b=p.FootprintLoad(str(K/'Package_SON.pretty'),'WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm')
def pads(f):
 return sorted((x.GetNumber(),x.GetPosition().x,x.GetPosition().y,x.GetSize().x,x.GetSize().y,x.GetLayerSet().FmtHex()) for x in f.Pads())
assert a and b and pads(a)==pads(b)
assert {x.GetNumber() for x in a.Pads() if x.GetNumber()}=={str(i) for i in range(1,10)}
for lib,item in [('Resistor_SMD','R_0603_1608Metric'),('Capacitor_SMD','C_0603_1608Metric')]:
 f=p.FootprintLoad(str(K/(lib+'.pretty')),item);assert {x.GetNumber() for x in f.Pads()}=={'1','2'}
board=H/'popcalc.kicad_pcb';sha=hashlib.sha256(board.read_bytes()).hexdigest()
assert sha=='e1db459dea67aab0e38242570beba51c0e358c71c99a5ba4fe945b04258e51b3'
b=p.LoadBoard(str(board));assert b.GetCopperLayerCount()==4
assert len(list(b.GetTracks()))==len(list(b.Zones()))==0
assert len(list(b.GetFootprints()))==150
out=dict(result='PASS',board_sha256=sha,copper_layers=4,footprints=150,tracks_vias=0,board_zones=0,review_land_matches_native_library_pads=True,flash_numbered_pads=9,passive_lands_load=True,physical_validation=False)
(V/'native-audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
