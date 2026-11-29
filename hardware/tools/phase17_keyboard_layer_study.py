"""Two-layer routing experiment only; canonical keyboard is never overwritten.

Run with KiCad Python: prepare | import. Keeps approved footprints, nets, key
positions and existing local switch terminal links from the immutable baseline.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17/layer-study';V.mkdir(exist_ok=True)
mode=argparse.ArgumentParser();mode.add_argument('mode',choices=['prepare','import']);args=mode.parse_args()
base=HW/'rev1/validation/baseline/preserved/pcb/popcalc-keyboard.kicad_pcb'
if args.mode=='prepare':
    board=p.LoadBoard(str(base))
    assert len(list(board.GetFootprints()))==98
    assert all(t.GetClass()=='PCB_TRACK' and t.GetLayer()==p.F_Cu for t in board.GetTracks())
    board.SetCopperLayerCount(2);board.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    output=V/'keyboard-two-layer-base.kicad_pcb';p.SaveBoard(str(output),board)
    # Baseline has no custom stack. State an explicit same-thickness allocation.
    text=output.read_text(encoding='utf8');assert '(stackup' not in text
    stack='\n(stackup (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)))'
    output.write_text(text.replace('(setup','(setup'+stack,1),encoding='utf8')
    board=p.LoadBoard(str(output));assert board.GetCopperLayerCount()==2
    assert p.ExportSpecctraDSN(board,str(V/'keyboard-two-layer.dsn'))
    (V/'prepare.json').write_text(json.dumps({'canonical_modified':False,'baseline':str(base.relative_to(HW)),
        'baseline_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),'footprints':98,'local_link_segments':len(list(board.GetTracks())),
        'candidate_layers':2,'thickness_mm':1.6,'qualification':'Routing/cost alternative only; no fabricator quote or assembled interconnect qualification'},indent=2)+'\n')
else:
    board=p.LoadBoard(str(V/'keyboard-two-layer-base.kicad_pcb'))
    assert p.ImportSpecctraSES(board,str(V/'keyboard-two-layer.ses'))
    repairs=0
    for track in board.GetTracks():
        if track.GetClass()=='PCB_TRACK' and track.GetWidth()<p.FromMM(.2):track.SetWidth(p.FromMM(.2));repairs+=1
    output=V/'keyboard-two-layer-routed.kicad_pcb';p.SaveBoard(str(output),board)
    (V/'import.json').write_text(json.dumps({'canonical_modified':False,'width_repairs':repairs},indent=2)+'\n')
for path in [V/'keyboard-two-layer-base.kicad_pcb',V/'keyboard-two-layer-routed.kicad_pcb']:
    if not path.exists():continue
    shutil.copy2(HW/'pcb/popcalc-keyboard.kicad_pro',path.with_suffix('.kicad_pro'))
    shutil.copy2(HW/'pcb/popcalc-keyboard.kicad_dru',path.with_suffix('.kicad_dru'))
(V/'fp-lib-table').write_text('(fp_lib_table (version 7)(lib (name "popcalc")(type "KiCad")(uri "${KIPRJMOD}/../../../libraries/footprints/popcalc.pretty")(options "")(descr "Project lands")))\n')
print('Two-layer keyboard',args.mode,'completed in scratch; canonical unchanged')
