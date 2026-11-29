"""Native read-only before/after PCB audit for the approved layer conversion."""
from pathlib import Path
import collections,hashlib,json
import pcbnew as p

H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/four-layer-conversion';B=V/'before'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old_path=B/'hardware/popcalc.kicad_pcb';new_path=H/'popcalc.kicad_pcb'
old=p.LoadBoard(str(old_path));new=p.LoadBoard(str(new_path));before_sha=sha(new_path)

def snapshot(b):
    fps={}
    for f in b.GetFootprints():
        pads=[]
        for a in f.Pads():
            pads.append(dict(number=a.GetNumber(),uuid=a.m_Uuid.AsString(),
                xy=[a.GetPosition().x,a.GetPosition().y],size=[a.GetSize().x,a.GetSize().y],
                drill=[a.GetDrillSize().x,a.GetDrillSize().y],angle=a.GetOrientationDegrees(),
                layers=a.GetLayerSet().FmtHex(),net=a.GetNetname()))
        lib_id=f.GetFPID()
        fps[f.GetReference()]=dict(uuid=f.m_Uuid.AsString(),position=[f.GetPosition().x,f.GetPosition().y],
            orientation=f.GetOrientationDegrees(),layer=f.GetLayer(),footprint=str(lib_id.GetLibNickname())+':'+str(lib_id.GetLibItemName()),
            pads=sorted(pads,key=lambda x:x['uuid']),rule_areas=len(list(f.Zones())))
    edges=sorted((x.m_Uuid.AsString(),x.GetShape(),x.GetStart().x,x.GetStart().y,x.GetEnd().x,x.GetEnd().y,x.GetWidth())
                 for x in b.GetDrawings() if x.GetLayer()==p.Edge_Cuts)
    return dict(footprints=fps,outline=edges,tracks=len(list(b.GetTracks())),board_zones=len(list(b.Zones())),
                thickness=b.GetDesignSettings().GetBoardThickness())

a=snapshot(old);b=snapshot(new);assert a==b,'Placement/pad/outline/routing/zone/thickness regression'
assert old.GetCopperLayerCount()==2 and new.GetCopperLayerCount()==4
layers=list(new.GetEnabledLayers().CuStack());assert layers==[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]
assert [new.GetLayerType(i) for i in layers]==[0,1,2,0]
assert set(new.GetEnabledLayers().Seq())-set(old.GetEnabledLayers().Seq())=={p.In1_Cu,p.In2_Cu}
assert not set(old.GetEnabledLayers().Seq())-set(new.GetEnabledLayers().Seq())
assert len(b['footprints'])==150 and b['tracks']==b['board_zones']==0
assert sum(x['rule_areas'] for x in b['footprints'].values())==49
assert abs(p.ToMM(b['thickness'])-1.6)<1e-9

# Exact byte equality outside the two permitted native configuration blocks.
from convert_four_layers import block
def strip(data):
    for tok in [b'(stackup',b'(layers']:
        start,end=block(data,tok);data=data[:start]+b'<PERMITTED_CONFIGURATION>'+data[end:]
    return data
assert strip(old_path.read_bytes())==strip(new_path.read_bytes())
# Record a short complete patch rather than reserialising the board.
import difflib
(V/'pcb-configuration.diff').write_text(''.join(difflib.unified_diff(old_path.read_text().splitlines(True),new_path.read_text().splitlines(True),
    fromfile='before/popcalc.kicad_pcb',tofile='after/popcalc.kicad_pcb')),encoding='utf8')

baseline=json.loads((V/'baseline-hashes.json').read_text())
immutable=[]
for name,h in baseline.items():
    if name.endswith(('.kicad_sch','.kicad_sym','.kicad_mod','.kicad_pro','.kicad_dru')) or name.endswith(('sym-lib-table','fp-lib-table')):
        assert sha(R/name)==h,name;immutable.append(name)
for name in ['architecture.json','stackup.json','board-contract.json']:
    d=json.loads((H/'rev1'/name).read_text())
    if name=='architecture.json':assert d['copper_layers']==4 and d['mode']=='single-board'
    elif name=='stackup.json':assert d['main']['copper_layer_count']==4 and d['main']['sha256']==before_sha
    else:
        assert d['boards']['main']['sha256']==before_sha and d['boards']['main']['copper_layers']==4
        original=json.loads((B/'hardware/rev1/board-contract.json').read_text())
        assert original['boards']['main']['placements']==d['boards']['main']['placements']
        assert original['boards']['main']['outline']==d['boards']['main']['outline']

erc={};drc={}
for stage in ['before','after']:
    d=json.loads((V/f'erc-{stage}.json').read_text())
    erc[stage]=dict(collections.Counter((x['severity']+':'+x['type']) for sheet in d['sheets'] for x in sheet['violations']))
    d=json.loads((V/f'drc-{stage}.json').read_text())
    drc[stage]={k:len(d[k]) for k in ['violations','unconnected_items','schematic_parity']}
    assert not d.get('ignored_checks',[])
assert erc['before']==erc['after']=={'warning:isolated_pin_label':150}
assert drc['before']==drc['after']=={'violations':0,'unconnected_items':341,'schematic_parity':47}
source=json.loads((V/'source-before.json').read_text());source_checked=[]
for name,h in source.items():
    suffix=Path(name).suffix
    if (name.startswith('firmware/') and suffix in ['.cpp','.c','.h','.hpp','.json','.csv']) or (
        name.startswith('hardware/') and suffix in ['.kicad_sch','.kicad_sym','.kicad_mod','.kicad_pro','.kicad_dru']):
        assert (R/name).is_file() and sha(R/name)==h,name;source_checked.append(name)
for name in ['hardware/rev1/bom.csv','hardware/docs/prototype-bom.csv','hardware/rev1/connectivity.json',
             'hardware/docs/gpio-plan.json','hardware/docs/module-pin-map.csv','hardware/mechanical/key-coordinates-hothmi.csv']:
    assert sha(R/name)==source[name],name;source_checked.append(name)
assert sha(new_path)==before_sha,'Read-only validation changed the PCB'
(V/'native-before.json').write_text(json.dumps(a,indent=2)+'\n')
(V/'native-after.json').write_text(json.dumps(b,indent=2)+'\n')
result=dict(status='PASS: four-layer configuration only; DESIGN IN PROGRESS',
    old_PCB_sha256=sha(old_path),new_PCB_sha256=before_sha,enabled_copper=[new.GetLayerName(i) for i in layers],
    thickness_mm=1.6,footprints_preserved=150,pad_records_preserved=sum(len(x['pads']) for x in b['footprints'].values()),
    outline_elements_preserved=len(b['outline']),footprint_rule_areas_preserved=49,tracks_vias=0,board_zones=0,
    unchanged_board_bytes_outside_layers_stackup=True,unchanged_schematic_library_rule_files=len(immutable),
    source_BOM_GPIO_key_files_preserved=len(source_checked),TPS63070_U4_placed='U4' in b['footprints'],
    ERC=erc,DRC=drc,controlled_impedance_verified=False,regulator_clearance_exception_applied=False,
    new_hardware_added=False,placement_routing_or_mechanical_changes=False,physical_testing=False)
(V/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
