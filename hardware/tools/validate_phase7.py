"""KiCad Python: verify saved preview membership and every placed pad's net."""
from pathlib import Path
import collections,csv,hashlib,json
import pcbnew as p
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase7'
D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'));C=json.loads((V/'connectivity.json').read_text())
placed=set();pads=0;drc={}
for name,info in D['boards'].items():
    path=HW/info['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256']
    b=p.LoadBoard(str(path));assert len(list(b.GetTracks()))==0 and b.GetAreaCount()==0
    assert b.GetCopperLayerCount()==info['copper_layers']
    for f in b.GetFootprints():
        ref=f.GetReference();assert ref in C and ref not in placed;placed.add(ref)
        assert f.GetFPID().GetLibItemName() == C[ref]['footprint'].split(':')[1]
        present=set()
        for pad in f.Pads():
            number=pad.GetNumber();present.add(number)
            assert number in C[ref]['pins'],(ref,number)
            assert pad.GetNetname()==C[ref]['pins'][number],(ref,number,pad.GetNetname(),C[ref]['pins'][number])
            pads+=1
        assert present==set(C[ref]['pins']),(ref,present,set(C[ref]['pins']))
    report=json.loads((V/f'drc-{name}.json').read_text())
    assert not report['ignored_checks'],report['ignored_checks']
    assert not report['violations'],report['violations']
    drc[name]={'geometric_violations':len(report['violations']),'unconnected_items':len(report['unconnected_items']),'parity':dict(collections.Counter(x['type'] for x in report.get('schematic_parity',[])))}
assert len(placed)==55 and set(D['unplaced_references'])==set(C)-placed
assert len(C)==188
cad=json.loads((V/'cad-integration.json').read_text())
assert cad['native_manifest_sha256']==hashlib.sha256((V/'native-board-manifest.json').read_bytes()).hexdigest()
assert not cad['seated_collisions'] and not cad['swollen_battery_collisions']
assert all(not x['collisions'] for k in ['insertion_positions','seating_positions','camera_positions'] for x in cad[k])
assert all(cad['continuous_corridor_check'].values())
assert len(cad['STEP_reopened'])==6 and all(x['valid'] for x in cad['STEP_reopened'])
assert hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest()=='42eaa91f23bbe32664abed643d3c5192421a3fbc8395a0ce0236a6d7f7371668'
assert not list((HW/'manufacturing').glob('*.gbr')) and not list((HW/'manufacturing').glob('*.drl'))
result={'status':'PASS for documented preview scope; prototype release BLOCKED','placed_references':55,'unplaced_references':133,'placed_pads_checked':pads,'all_placed_pad_nets_match_schematic':True,'DRC':drc,'ignored_DRC_checks':0,'native_outline_CAD_match':True,'STEP_reopened':6,'rigid_collisions':0,'approved_key_geometry_preserved':True,'tracks':0,'zones':0}
(V/'final-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
