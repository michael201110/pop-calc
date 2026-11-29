"""Prepare or accept ONE PCB from the existing root schematic, no routes/fills.

Candidate preserves 150 footprint identities, XY positions, sides and pad nets.
The flat-board height/assembly fit is deliberately NOT carried over from the old
multi-Z split design. No enclosure model is built here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import pcbnew as p
from phase17_layer_limits import replace_stack

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17';S=V/'single-board';S.mkdir(exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['prepare','accept']);args=parser.parse_args()
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
sources={'main':HW/'popcalc.kicad_pcb',**{name:HW/f'pcb/popcalc-{name}.kicad_pcb' for name in ('keyboard','usb','service')}}
candidate=S/'popcalc-unified-candidate.kicad_pcb'
def fingerprint(board):
    return {f.GetReference():[f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),f.GetPath().AsString(),
             sorted([q.GetNumber(),q.GetNetname(),q.GetPosition().x,q.GetPosition().y] for q in f.Pads())] for f in board.GetFootprints()}
if args.mode=='prepare':
    checkpoint=S/'split-placement-checkpoint';assert not checkpoint.exists(),'Never overwrite the preserved split checkpoint'
    checkpoint.mkdir()
    shutil.copytree(HW/'pcb',checkpoint/'pcb')
    for name in ['popcalc.kicad_pcb','popcalc.kicad_pro','popcalc.kicad_sch','popcalc.kicad_dru']:
        path=HW/name
        if path.exists():shutil.copy2(path,checkpoint/name)
    shutil.copytree(HW/'rev1/step',checkpoint/'step')
    old={};hashes={}
    board=p.LoadBoard(str(sources['main']))
    for name,path in sources.items():
        hashes[name]=sha(path);source=p.LoadBoard(str(path));before=fingerprint(source)
        assert not (old.keys() & before.keys());old.update(before)
        if name=='main':continue
        for f in source.GetFootprints():
            clone=p.FOOTPRINT(f)
            for pad in clone.Pads():
                netname=pad.GetNetname()
                if netname and not board.FindNet(netname):board.Add(p.NETINFO_ITEM(board,netname))
                if netname:pad.SetNet(board.FindNet(netname))
            board.Add(clone)
    assert len(old)==150 and fingerprint(board)==old
    assert not list(board.GetTracks())
    for zone in list(board.Zones()):
        if not zone.GetIsRuleArea():board.Delete(zone)
    for drawing in list(board.GetDrawings()):board.Delete(drawing)
    # PCB-only draft: join the old top/keyboard/bottom regions; inter-board flex
    # notches are obsolete. Camera/display clearances remain provisional.
    outline=[(5,14),(49,14),(49,31),(77,31),(77,44.5),(90,44.5),(90,177.5),(5,177.5)]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        edge=p.PCB_SHAPE();edge.SetShape(p.SHAPE_T_SEGMENT);edge.SetLayer(p.Edge_Cuts);edge.SetWidth(p.FromMM(.05))
        edge.SetStart(p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1])));edge.SetEnd(p.VECTOR2I(p.FromMM(b[0]),p.FromMM(b[1])));board.Add(edge)
    board.SetCopperLayerCount(2);p.SaveBoard(str(candidate),board)
    text,stack=replace_stack(candidate.read_text(encoding='utf8'),2);candidate.write_text(text,encoding='utf8')
    shutil.copy2(HW/'popcalc.kicad_pro',candidate.with_suffix('.kicad_pro'))
    if (HW/'popcalc.kicad_dru').exists():shutil.copy2(HW/'popcalc.kicad_dru',candidate.with_suffix('.kicad_dru'))
    # A single project-local library table for candidate validation only.
    (S/'fp-lib-table').write_text('(fp_lib_table (version 7)(lib (name "popcalc")(type "KiCad")(uri "${KIPRJMOD}/../../../libraries/footprints/popcalc.pretty")(options "")(descr "Project lands")))\n')
    record={'source_sha256':hashes,'footprints':old,'candidate_sha256':sha(candidate),'outline':outline,'stack':stack,
            'root_schematic':'hardware/popcalc.kicad_sch','copper_layers':2,'tracks':0,'fills':0,
            'mechanical_fit':'UNQUALIFIED: previous split boards occupied different Z planes. Set shared PCB height and resolve display/battery/key/USB stacks in Fusion.'}
    (S/'consolidation.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Prepared single two-layer PCB:150 preserved footprints; no tracks/fills; native DRC required')
else:
    record=json.loads((S/'consolidation.json').read_text());drc=json.loads((S/'candidate-drc.json').read_text())
    assert not drc['violations'] and not drc['ignored_checks'],'Fix native DRC before acceptance'
    assert sha(candidate)==record['candidate_sha256']
    for name,path in sources.items():assert sha(path)==record['source_sha256'][name],path
    board=p.LoadBoard(str(candidate));assert fingerprint(board)==record['footprints'] and not list(board.GetTracks())
    assert board.GetCopperLayerCount()==2 and not [z for z in board.Zones() if not z.GetIsRuleArea()]
    shutil.copy2(candidate,HW/'popcalc.kicad_pcb')
    # Delete only verified, archived split-project files, never unrelated files.
    active=(HW/'pcb').resolve();archived=S/'split-placement-checkpoint/pcb'
    assert active.parent==HW.resolve()
    for path in active.iterdir():
        assert path.is_file() and (path.name=='fp-lib-table' or path.name.startswith(('popcalc-keyboard.','popcalc-usb.','popcalc-service.'))),path
        assert sha(path)==sha(archived/path.name),path
    for path in list(active.iterdir()):path.unlink()
    active.rmdir()
    for path in list((HW/'rev1/step').glob('*.step')):
        if path.name.startswith(('main-','keyboard-','usb-','service-')):
            assert sha(path)==sha(S/'split-placement-checkpoint/step'/path.name);path.unlink()
    architecture={'version':2,'mode':'single-board','canonical_pcb':'hardware/popcalc.kicad_pcb',
        'canonical_project':'hardware/popcalc.kicad_pro','root_schematic':record['root_schematic'],
        'schematic_structure':'Existing ten hierarchical sheets, one connected schematic project/netlist, one PCB',
        'copper_layers':2,'maximum_layers':4,'routing':'USER MANUAL: leave unrouted, no fills',
        'split_boards_removed_from_active_project':True,'checkpoint':str((S/'split-placement-checkpoint').relative_to(HW)),
        'device_z_mm':None,'mechanical_fit':record['mechanical_fit']}
    (HW/'rev1/architecture.json').write_text(json.dumps(architecture,indent=2)+'\n')
    print('Accepted ONE canonical two-layer PCB. Active split board files removed; checkpoint preserved.')
