"""Final native saved-board pad/net, local track and scope audit (KiCad Python)."""
from pathlib import Path
import csv,hashlib,json,collections
import pcbnew as p
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10'
D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'));C=json.loads((HW/'validation/phase8/connectivity.json').read_text())
refs=set();pad_count=0;tracks=0;rules=0;DRC={};track_rows=[]
for name,info in D['boards'].items():
    path=HW/info['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256'];b=p.LoadBoard(str(path))
    for f in b.GetFootprints():
        ref=f.GetReference();assert ref in C and ref not in refs;refs.add(ref);numbers=set()
        for pad in f.Pads():
            number=pad.GetNumber();numbers.add(number);pad_count+=1
            assert pad.GetNetname()==C[ref]['pins'][number],(ref,number)
        assert numbers==set(C[ref]['pins'])
        if ref.startswith('SW'):
            assert len(list(f.Pads()))==4
            assert len(list(f.Zones()))==1 and all(z.GetIsRuleArea() for z in f.Zones());rules+=1
            # Check native tracks form each reviewed same-pin bridge.
            x,y=f.GetPosition().x,f.GetPosition().y
            for pin in ['1','2']:
                pads=[pad for pad in f.Pads() if pad.GetNumber()==pin]
                graph=collections.defaultdict(set)
                for t in b.GetTracks():
                    if t.GetNetname()!=C[ref]['pins'][pin]:continue
                    a=(t.GetStart().x,t.GetStart().y);c=(t.GetEnd().x,t.GetEnd().y);graph[a].add(c);graph[c].add(a)
                # Electrical contact is overlap with the rectangular land, not
                # exact centre equality (KiCad IU rounding may differ by1nm).
                def inside(node,pad):
                    centre=pad.GetPosition();size=pad.GetSize()
                    return abs(node[0]-centre.x)<=size.x/2 and abs(node[1]-centre.y)<=size.y/2
                starts={node for node in graph if inside(node,pads[0])}
                targets={node for node in graph if inside(node,pads[1])}
                assert starts and targets
                seen=set(starts);todo=list(starts)
                while todo:
                    for n in graph[todo.pop()]-seen:seen.add(n);todo.append(n)
                assert seen & targets,(ref,pin)
    for t in b.GetTracks():
        assert t.GetClass()=='PCB_TRACK' and t.GetLayer()==p.F_Cu
        assert abs(p.ToMM(t.GetWidth())-.2)<1e-6
        assert any(t.GetNetname()==C[f'SW{i}']['pins'][pin] for i in range(1,50) for pin in ['1','2'])
        tracks+=1
        track_rows.append({'board':name,'net':t.GetNetname(),'start':[p.ToMM(t.GetStart().x),p.ToMM(t.GetStart().y)],'end':[p.ToMM(t.GetEnd().x),p.ToMM(t.GetEnd().y)],'width_mm':p.ToMM(t.GetWidth())})
    assert b.GetAreaCount()==0
    r=json.loads((V/f'drc-{name}.json').read_text());assert not r['violations'] and not r['ignored_checks']
    DRC[name]={'geometric_violations':0,'unconnected_items':len(r['unconnected_items']),'schematic_parity':dict(collections.Counter(v['type'] for v in r.get('schematic_parity',[])))}
assert len(refs)==104 and len(set(C)-refs)==84 and pad_count==387 and tracks==294 and rules==49
cad=json.loads((V/'cad-integration.json').read_text())
assert cad['native_manifest_sha256']==hashlib.sha256((V/'native-board-manifest.json').read_bytes()).hexdigest()
assert not cad['seated_collisions'] and not cad['swollen_battery_collisions']
assert all(not x['collisions'] for k in ['insertion_positions','seating_positions','camera_positions'] for x in cad[k])
assert all(cad['continuous_corridor_check'].values()) and len(cad['STEP_reopened'])==6
keyhash=hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest()
assert keyhash=='42eaa91f23bbe32664abed643d3c5192421a3fbc8395a0ce0236a6d7f7371668'
r={'status':'CONDITIONAL preview; manufacture BLOCKED','placed':104,'unplaced':84,'pad_nets_checked':pad_count,'local_switch_bridges':98,'track_segments':tracks,'switch_rule_areas':rules,'copper_zones':0,'DRC':DRC,'rigid_collisions':0,'STEPs_reopened':6,'approved_key_hash':keyhash,'tolerance_and_flex_release':'BLOCKED; see tolerance-flex-review.json'}
(V/'final-audit.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
(V/'track-segments.json').write_text(json.dumps(track_rows,indent=2)+'\n')
