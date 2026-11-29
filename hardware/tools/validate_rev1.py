"""KiCad Python: saved-source audit, ERC/DRC/STEP exports and coordinate contract.

Run using the installed KiCad python.exe. Does not regenerate/reroute boards.
"""
from pathlib import Path
import collections
import csv
import hashlib
import json
import subprocess
import time
import argparse
import sys
import pcbnew as p

parser=argparse.ArgumentParser();parser.add_argument('--placement-only',action='store_true',help='Require no tracks/vias/fills; user will route manually')
args=parser.parse_args()
HW=Path(__file__).resolve().parents[1];V=HW/'rev1/validation';V.mkdir(parents=True,exist_ok=True)
if (HW/'rev1/architecture.json').exists() and json.loads((HW/'rev1/architecture.json').read_text()).get('mode')=='single-board':
    raise SystemExit(subprocess.call([sys.executable,str(HW/'tools/validate_single_board.py')]))
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
C=json.loads((HW/'rev1/connectivity.json').read_text())
P=json.loads((HW/'mechanical/cad/parameters.json').read_text())
before=json.loads((V/'baseline/native-before.json').read_text())
contract={'version':1,'coordinates':'mm; device X right, Y down, Z front to rear; KiCad XY = device XY','boards':{}}
audit={'classification':'DESIGN IN PROGRESS','physical_validation':False,'boards':{},'schematic_change':'F1 footprint property only; all electrical values/pins unchanged'}
placed={};pad_count=0


def run(name,args):
    begin=time.monotonic();process=subprocess.run(list(map(str,args)),capture_output=True,text=True,encoding='utf8',errors='replace')
    (V/f'{name}.log').write_text(process.stdout+process.stderr,encoding='utf8')
    (V/f'{name}-command.json').write_text(json.dumps({'command':list(map(str,args)),'returncode':process.returncode,'seconds':time.monotonic()-begin},indent=2)+'\n')
    if process.returncode:raise RuntimeError(name+' command failed; inspect log')
    print(name,(process.stdout+process.stderr)[-180:],flush=True)


for source,expected in before.items():
    if source.endswith('.kicad_sch'):
        actual=hashlib.sha256((HW.parent/source).read_bytes()).hexdigest()
        if source.replace('\\','/')=='hardware/schematics/power.kicad_sch':
            assert actual==json.loads((HW/'rev1/sources/fuse-land-review.json').read_text())['schematic_sha256']
        else:assert actual==expected,source
run('erc',[K,'sch','erc','--format','json','--severity-all','-o',V/'erc.json',HW/'popcalc.kicad_sch'])
for name,file in [('main','popcalc.kicad_pcb'),*[(n,f'pcb/popcalc-{n}.kicad_pcb') for n in ('keyboard','usb','service')]]:
    path=HW/file;board=p.LoadBoard(str(path));nodes={};placements=[]
    for edge in board.GetDrawings():
        if edge.GetLayer()!=p.Edge_Cuts:continue
        assert edge.GetShape()==p.SHAPE_T_SEGMENT
        a=(edge.GetStart().x,edge.GetStart().y);b=(edge.GetEnd().x,edge.GetEnd().y)
        nodes.setdefault(a,[]).append(b);nodes.setdefault(b,[]).append(a)
    assert nodes and all(len(v)==2 for v in nodes.values())
    start=min(nodes);outline=[];current=start;previous=None
    while True:
        outline.append([p.ToMM(current[0]),p.ToMM(current[1])]);nxt=next(x for x in nodes[current] if x!=previous);previous,current=current,nxt
        if current==start:break
        assert len(outline)<=len(nodes)
    assert len(outline)==len(nodes)
    for f in board.GetFootprints():
        ref=f.GetReference();assert ref in C and ref not in placed;placed[ref]=name
        pads=list(f.Pads());assert {x.GetNumber() for x in pads}==set(C[ref]['pins'])
        for pad in pads:
            assert pad.GetNetname()==C[ref]['pins'][pad.GetNumber()],(ref,pad.GetNumber(),pad.GetNetname())
            pad_count+=1
        bbox=f.GetBoundingBox(False,False)
        placements.append({'reference':ref,'x_mm':p.ToMM(f.GetPosition().x),'y_mm':p.ToMM(f.GetPosition().y),
                           'angle_deg':f.GetOrientationDegrees(),'front':f.GetLayer()==p.F_Cu,
                           'bbox_xy_mm':[p.ToMM(bbox.GetX()),p.ToMM(bbox.GetY()),p.ToMM(bbox.GetWidth()),p.ToMM(bbox.GetHeight())]})
    box=P['main_pcb']['box'] if name=='main' else P['keyboard']['pcb'] if name=='keyboard' else P['usb']['daughterboard'] if name=='usb' else P['service']['board']
    contract['boards'][name]={'source':file,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'outline':outline,'device_z_mm':box[2],
                              'thickness_mm':p.ToMM(board.GetDesignSettings().GetBoardThickness()),'placements':placements,'footprints':len(placements)}
    tracks=list(board.GetTracks());counts=collections.Counter(t.GetClass() for t in tracks)
    run('drc-'+name,[K,'pcb','drc','--format','json','--severity-all','--all-track-errors',*(['--schematic-parity'] if name=='main' else []),'-o',V/f'drc-{name}.json',path])
    drc=json.loads((V/f'drc-{name}.json').read_text());assert not drc['violations'],(name,drc['violations']);assert not drc['ignored_checks']
    audit['boards'][name]={'placed':len(placements),'track_segments':counts['PCB_TRACK'],'vias':counts['PCB_VIA'],
                            'copper_zones':board.GetAreaCount(),'geometric_violations':len(drc['violations']),
                            'unconnected_items':len(drc['unconnected_items']),'main_only_parity':len(drc.get('schematic_parity',[]))}
    run('step-'+name,[K,'pcb','export','step','--force','--board-only','-o',HW/f'rev1/step/{name}-board-kicad.step',path])
keys=list(csv.DictReader((HW/'mechanical/key-coordinates-hothmi.csv').open()))
keyboard=p.LoadBoard(str(HW/'pcb/popcalc-keyboard.kicad_pcb'));fps={f.GetReference():f for f in keyboard.GetFootprints()}
for key in keys:
    pos=fps[key['switch']].GetPosition()
    assert abs(p.ToMM(pos.x)-(float(key['x'])+float(key['width'])/2))<1e-6
    assert abs(p.ToMM(pos.y)-(float(key['y'])+float(key['height'])/2))<1e-6
assert len(keys)==49
if args.placement_only:
    assert all(not b['track_segments'] and not b['vias'] and not b['copper_zones'] for b in audit['boards'].values())
    audit['routing_mode']='PLACEMENT ONLY; intentionally unrouted at user request'
else:assert audit['boards']['keyboard']['unconnected_items']==0
rows=[]
for ref,data in C.items():
    intended=placed.get(ref,'usb' if ref in ('J1','U3','R6','R7') else 'service' if ref in ('SW50','SW51','SW52','SW53','J4') else 'main')
    rows.append({'reference':ref,'value':data['value'],'intended_board':intended,'present_board':placed.get(ref,'UNPLACED'),
                 'footprint':data['footprint'],'class':'PCB test feature' if ref.startswith('TP') else 'physical component',
                 'qualification':'assigned; exact procurement/height not universally qualified' if data['footprint'] else 'BLOCKED: exact part/land verification required',
                 'nets':';'.join(sorted(set(data['pins'].values())))})
for filename,subset in [('reference-reconciliation.csv',rows),('unassigned-footprints.csv',[x for x in rows if not x['footprint']])]:
    with (HW/'rev1'/filename).open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0]);writer.writeheader();writer.writerows(subset)
audit.update(references=len(C),placed=len(placed),globally_unplaced=len(C)-len(placed),pad_nets_checked=pad_count,
             footprints_assigned=sum(bool(x['footprint']) for x in C.values()),unassigned=sum(not x['footprint'] for x in C.values()),
             key_centres_checked=49,approved_key_sha256=hashlib.sha256((HW/'mechanical/key-coordinates-hothmi.csv').read_bytes()).hexdigest())
(HW/'rev1/board-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
(V/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit,indent=2))
