"""User-requested placement-only handoff; preserve a routed checkpoint first.

Run once using KiCad Python. Never rerun over subsequent manual routing.
Footprints, pad/net assignments, outlines and rule areas are retained.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import hashlib
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17';checkpoint=V/'routed-checkpoint'
assert not checkpoint.exists(),'Checkpoint already exists: refuse to overwrite preserved routing or later manual work'
checkpoint.mkdir()
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
contract=json.loads((HW/'rev1/board-contract.json').read_text())
fingerprint=lambda b:{f.GetReference():(f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),
    sorted((pad.GetNumber(),pad.GetNetname(),pad.GetPosition().x,pad.GetPosition().y) for pad in f.Pads())) for f in b.GetFootprints()}
report={'user_requested':'Placement only: no tracks, routed vias or copper fills','boards':{},'checkpoint':str(checkpoint.relative_to(HW)),
        'enclosure_modified':False,'rule_areas_retained':True}
for name,item in contract['boards'].items():
    path=HW/item['source'];assert sha(path)==item['sha256'],path
    target=checkpoint/item['source'];target.parent.mkdir(parents=True,exist_ok=True)
    for source in [path,path.with_suffix('.kicad_pro'),path.with_suffix('.kicad_dru')]:
        if source.exists():shutil.copy2(source,target.with_suffix(source.suffix))
for name in ['board-contract.json','validation/audit.json','validation/drc-main.json','validation/drc-keyboard.json','validation/drc-usb.json','validation/drc-service.json']:
    source=HW/'rev1'/name;target=checkpoint/Path(name).name;shutil.copy2(source,target)
for name,item in contract['boards'].items():
    path=HW/item['source'];board=p.LoadBoard(str(path));before=fingerprint(board)
    tracks=list(board.GetTracks());zones=[z for z in board.Zones() if not z.GetIsRuleArea()]
    removed={'segments':sum(t.GetClass()=='PCB_TRACK' for t in tracks),'vias':sum(t.GetClass()=='PCB_VIA' for t in tracks),'copper_zones':len(zones)}
    for track in tracks:board.Delete(track)
    for zone in zones:board.Delete(zone)
    p.SaveBoard(str(path),board);again=p.LoadBoard(str(path))
    assert not list(again.GetTracks()) and not [z for z in again.Zones() if not z.GetIsRuleArea()]
    assert before==fingerprint(again) and again.GetCopperLayerCount()<=4
    report['boards'][name]={'source':item['source'],'checkpoint_sha256':sha(checkpoint/item['source']),
        'placement_sha256':sha(path),'footprints':len(before),'layers':again.GetCopperLayerCount(),
        'removed':removed,'remaining_segments':0,'remaining_routed_vias':0,'remaining_copper_zones':0}
(checkpoint/'checkpoint.json').write_text(json.dumps(report,indent=2)+'\n')
(V/'placement-only-handoff.json').write_text(json.dumps(report,indent=2)+'\n')
(checkpoint/'README.md').write_text('# Preserved routed checkpoint\n\nHistorical routed subset before the user requested placement-only working boards. Canonical editable boards remain under hardware/ and hardware/pcb/. Do not treat this checkpoint as the current design or overwrite later manual routing. Net assignments, footprints and outline poses match the placement handoff.\n')
print('PASS: all four canonical boards are placement-only; footprints/nets/keepouts retained; routed checkpoint preserved')
