"""Validate the canonical ONE-board placement draft; never routes or fills copper."""
from pathlib import Path
import collections
import csv
import hashlib
import json
import subprocess
import pcbnew as p

HW=Path(__file__).resolve().parents[1];ROOT=HW.parent;V=HW/'rev1/validation';S=HW/'rev1/phase17/single-board'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
C=json.loads((HW/'rev1/connectivity.json').read_text());path=HW/'popcalc.kicad_pcb';board=p.LoadBoard(str(path))
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
bindings=json.loads((S/'schematic-bindings.json').read_text())
assert json.loads((HW/'rev1/architecture.json').read_text())['mode']=='single-board'
assert not (HW/'pcb').exists(),'Active split PCB directory must not remain'
assert board.GetCopperLayerCount()==2 and not list(board.GetTracks())
assert not [z for z in board.Zones() if not z.GetIsRuleArea()]
placed={};pad_count=0;placements=[]
for f in board.GetFootprints():
    ref=f.GetReference();assert ref in C and ref not in placed;placed[ref]=f
    assert {pad.GetNumber() for pad in f.Pads()}==set(C[ref]['pins'])
    for pad in f.Pads():assert pad.GetNetname()==C[ref]['pins'][pad.GetNumber()];pad_count+=1
    assert f.GetPath().AsString() in bindings[ref], 'Footprint must bind to its actual schematic symbol'
    box=f.GetBoundingBox(False,False)
    placements.append({'reference':ref,'x_mm':p.ToMM(f.GetPosition().x),'y_mm':p.ToMM(f.GetPosition().y),
        'angle_deg':f.GetOrientationDegrees(),'front':f.GetLayer()==p.F_Cu,
        'bbox_xy_mm':[p.ToMM(box.GetX()),p.ToMM(box.GetY()),p.ToMM(box.GetWidth()),p.ToMM(box.GetHeight())]})
keys=list(csv.DictReader((HW/'mechanical/key-coordinates-hothmi.csv').open()))
outline_data=json.loads((S/'outline.json').read_text()) if (S/'outline.json').exists() else {}
dx,dy=outline_data.get('layout_translation_mm',[0,0])
for key in keys:
    pos=placed[key['switch']].GetPosition()
    assert abs(p.ToMM(pos.x)-dx-float(key['x'])-float(key['width'])/2)<1e-6
    assert abs(p.ToMM(pos.y)-dy-float(key['y'])-float(key['height'])/2)<1e-6
assert len(keys)==49 and len(placed)==150 and pad_count==486
assert path.read_text(encoding='utf8').count('(keepout')==49,'Keep all switch copper/via keepouts'
def run(name,args):
    result=subprocess.run(list(map(str,args)),capture_output=True,text=True,encoding='utf8',errors='replace')
    (S/f'{name}.log').write_text(result.stdout+result.stderr,encoding='utf8')
    (S/f'{name}-command.json').write_text(json.dumps({'command':list(map(str,args)),'returncode':result.returncode},indent=2)+'\n')
    assert result.returncode==0,(name,result.stdout,result.stderr)
    print(name,(result.stdout+result.stderr)[-140:],flush=True)
run('erc',[K,'sch','erc','--format','json','--severity-all','-o',V/'erc.json',HW/'popcalc.kicad_sch'])
run('drc',[K,'pcb','drc','--format','json','--severity-all','--all-track-errors','--schematic-parity','-o',V/'drc-main.json',path])
drc=json.loads((V/'drc-main.json').read_text());assert not drc['violations'] and not drc['ignored_checks']
assert len(drc['schematic_parity'])==len(C)-len(placed)
run('netlist',[K,'sch','export','netlist','--format','kicadsexpr','-o',V/'current.net',HW/'popcalc.kicad_sch'])
run('step',[K,'pcb','export','step','--force','--board-only','-o',HW/'rev1/step/popcalc-unified-board-kicad.step',path])
outline_record=S/'outline.json'
record=json.loads((outline_record if outline_record.exists() else S/'consolidation.json').read_text());outline=record['outline']
contract={'version':2,'architecture':'single-board','coordinates':'mm; X right/Y down. Shared device Z intentionally UNQUALIFIED; set it in Fusion.',
    'boards':{'main':{'source':'popcalc.kicad_pcb','sha256':sha(path),'outline':outline,'device_z_mm':None,
        'board_local_face_z_mm':0,'thickness_mm':1.6,'copper_layers':2,'placements':placements,'footprints':150}}}
(HW/'rev1/board-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
rows=[]
for ref,data in C.items():
    rows.append({'reference':ref,'value':data['value'],'intended_board':'main','present_board':'main' if ref in placed else 'UNPLACED',
        'footprint':data['footprint'],'class':'PCB test feature' if ref.startswith('TP') else 'physical component',
        'qualification':'Placement only; exact part/height qualification remains separate' if ref in placed else 'Unplaced: package/part/subsystem review pending',
        'nets':';'.join(sorted(set(data['pins'].values())))})
for filename,subset in [('reference-reconciliation.csv',rows),('unassigned-footprints.csv',[r for r in rows if not r['footprint']])]:
    with (HW/'rev1'/filename).open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0]);writer.writeheader();writer.writerows(subset)
for bom in [HW/'rev1/bom.csv',HW/'docs/prototype-bom.csv']:
    with bom.open(encoding='utf8',newline='') as stream:reader=csv.DictReader(stream);fields=reader.fieldnames;data=list(reader)
    if 'board' in fields:
        for row in data:
            if row['reference'] in C:row['board']='main'
        with bom.open('w',encoding='utf8',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(data)
stack=[['F.Mask','Top Solder Mask',.01],['F.Cu','copper',.035],['dielectric 1','core',1.51],['B.Cu','copper',.035],['B.Mask','Bottom Solder Mask',.01]]
(HW/'rev1/stackup.json').write_text(json.dumps({'main':{'file':'popcalc.kicad_pcb','sha256':sha(path),'layers':stack,'copper_layer_count':2,'total_mm':1.6,
    'status':'Two-layer placement default, four maximum if justified; material/impedance/fabricator qualification pending'}},indent=2)+'\n')
audit={'classification':'SINGLE-BOARD PLACEMENT DRAFT — NOT FOR FABRICATION','physical_validation':False,'references':len(C),
    'placed':len(placed),'globally_unplaced':len(C)-len(placed),'pad_nets_checked':pad_count,
    'footprints_assigned':sum(bool(c['footprint']) for c in C.values()),'unassigned':sum(not c['footprint'] for c in C.values()),
    'key_centres_checked':49,'approved_key_sha256':sha(HW/'mechanical/key-coordinates-hothmi.csv'),
    'routing_mode':'Intentionally unrouted/no fills at user request','schematic':'One root project, ten hierarchical sheets, one PCB',
    'boards':{'main':{'placed':150,'track_segments':0,'vias':0,'copper_zones':0,'layers':2,'geometric_violations':0,
        'unconnected_items':len(drc['unconnected_items']),'schematic_parity':len(drc['schematic_parity'])}},
    'mechanical_fit':'Unified device height, key stems, LCD/battery/USB and cartridge clearances require Fusion review; old split-Z validation does not apply'}
(V/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');(S/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))
