"""Check electrical candidate identities; emit electronics-only height allocations.

Run with KiCad Python. Does not modify a PCB or generate enclosure geometry.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import json
import argparse
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
C=json.loads((HW/'rev1/connectivity.json').read_text())
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
parser=argparse.ArgumentParser();parser.add_argument('--candidate',default='main-grouped-four-replayed.kicad_pcb')
args=parser.parse_args();candidate=(V/args.candidate).resolve()
board=p.LoadBoard(str(candidate));old=p.LoadBoard(str(V/'baseline/preserved/popcalc.kicad_pcb'))
fingerprint=lambda f:(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),
                      sorted((pad.GetNumber(),pad.GetNetname(),pad.GetPosition().x,pad.GetPosition().y) for pad in f.Pads()))
new_refs={f.GetReference():f for f in board.GetFootprints()}
for f in old.GetFootprints():assert fingerprint(f)==fingerprint(new_refs[f.GetReference()]),f.GetReference()
edges=lambda b:sorted((e.GetStart().x,e.GetStart().y,e.GetEnd().x,e.GetEnd().y) for e in b.GetDrawings() if e.GetLayer()==p.Edge_Cuts)
assert edges(old)==edges(board),'Board outline changed'
assert board.GetDesignSettings().GetBoardThickness()==old.GetDesignSettings().GetBoardThickness()
pad_checks=0
for ref,f in new_refs.items():
    assert {pad.GetNumber() for pad in f.Pads()}==set(C[ref]['pins']),ref
    for pad in f.Pads():assert pad.GetNetname()==C[ref]['pins'][pad.GetNumber()];pad_checks+=1
baseline=json.loads((V/'baseline/source-hashes.json').read_text())
for name,expected in baseline.items():
    if name.endswith('.kicad_sch'):assert sha(HW.parent/name)==expected,name
allocations=[]
for record in json.loads((V/'placement.json').read_text()):
    ref=record['reference'];f=new_refs[ref];bb=f.GetBoundingBox(False,False)
    assert f.IsFlipped(),ref
    allocations.append({**record,'x_mm':p.ToMM(f.GetPosition().x),'y_mm':p.ToMM(f.GetPosition().y),
                        'rotation':(180-f.GetOrientationDegrees())%360,'box_mm':[p.ToMM(bb.GetX()),p.ToMM(bb.GetY()),8.2,
                        p.ToMM(bb.GetWidth()),p.ToMM(bb.GetHeight()),record['height_allocation_mm']]})
report={'candidate':str(candidate.relative_to(HW.parent)),'candidate_sha256':sha(candidate),
        'main_footprints':len(new_refs),'main_pad_nets_checked':pad_checks,'new_support_placements':allocations,
        'old_footprints_unchanged':True,'outline_unchanged':True,'schematics_unchanged':True,
        'scope':'Electronics envelopes only; no enclosure generation; mounted heights remain allocations.'}
(V/'candidate-review.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS:',len(new_refs),'main footprints;',pad_checks,'pad nets;',len(allocations),'new allocations')
