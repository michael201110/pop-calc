"""Candidate low-voltage support-plane/fanout implementation; not current certification."""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import json
import math
import argparse
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17'
parser=argparse.ArgumentParser()
parser.add_argument('--input',default='main-candidate.kicad_pcb')
parser.add_argument('--output',default='main-plane-candidate.kicad_pcb')
parser.add_argument('--two-layer',action='store_true')
args=parser.parse_args()
board=p.LoadBoard(str(V/args.input))
if args.two_layer:
    from phase17_layer_limits import replace_stack
    board.SetCopperLayerCount(2)
    temporary=V/'layer-study/main-two-grouped-unrouted.kicad_pcb';p.SaveBoard(str(temporary),board)
    text,_=replace_stack(temporary.read_text(encoding='utf8'),2);temporary.write_text(text,encoding='utf8')
    board=p.LoadBoard(str(temporary))
outline=json.loads((HW/'rev1/board-contract.json').read_text())['boards']['main']['outline']
def xy(q):return (p.ToMM(q.x),p.ToMM(q.y))
def point(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def dist_segment(q,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1];length=dx*dx+dy*dy
    t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/length)) if length else 0
    return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def inside(q):
    result=False
    for a,b in zip(outline,outline[1:]+outline[:1]):
        if dist_segment(q,a,b)<.82:return False
        if (a[1]>q[1])!=(b[1]>q[1]) and q[0]<(b[0]-a[0])*(q[1]-a[1])/(b[1]-a[1])+a[0]:result=not result
    return result
def rectangle_distance(q,b):
    return math.hypot(max(b[0]-q[0],0,q[0]-b[2]),max(b[1]-q[1],0,q[1]-b[3]))
pads=[];bounds=[];copper=[];via_positions=[]
for track in board.GetTracks():
    if track.GetClass()=='PCB_TRACK':copper.append((xy(track.GetStart()),xy(track.GetEnd()),p.ToMM(track.GetWidth()),track.GetNetname()))
for f in board.GetFootprints():
    bb=f.GetBoundingBox(False,False);bounds.append((f.GetReference(),[p.ToMM(bb.GetX()),p.ToMM(bb.GetY()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())]))
    for pad in f.Pads():
        bb=pad.GetBoundingBox();pads.append((f,pad,[p.ToMM(bb.GetX()),p.ToMM(bb.GetY()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())]))
def clear(q,net,radius):
    for _,pad,b in pads:
        if pad.GetNetname()!=net and rectangle_distance(q,b)<radius+.205:return False
    for a,b,w,n in copper:
        if n!=net and dist_segment(q,a,b)<radius+w/2+.205:return False
    return True
def escape(f,pad):
    net=pad.GetNetname();start=xy(pad.GetPosition());cx,cy=xy(f.GetPosition());dx,dy=start[0]-cx,start[1]-cy
    if f.GetReference()=='U1':
        dx,dy=(math.copysign(1,dx),0) if abs(dx)>=abs(dy) else (0,math.copysign(1,dy))
    angle=math.atan2(dy,dx)
    for length in [1.15,1.45,1.75,2.05,2.4]:
        for turn in [0,30,-30,60,-60,90,-90]:
            direction=angle+math.radians(turn);q=(start[0]+length*math.cos(direction),start[1]+length*math.sin(direction))
            if not inside(q) or not clear(q,net,.3):continue
            if any(math.dist(q,other)<.65 for other in via_positions):continue
            if any(ref!=f.GetReference() and rectangle_distance(q,b)<.15 for ref,b in bounds):continue
            steps=max(2,int(length/.05))
            if not all(clear((start[0]+(q[0]-start[0])*i/steps,start[1]+(q[1]-start[1])*i/steps),net,.1) for i in range(steps+1)):continue
            via=p.PCB_VIA(board);via.SetPosition(point(q));via.SetWidth(p.FromMM(.6));via.SetDrill(p.FromMM(.3));via.SetLayerPair(p.F_Cu,p.B_Cu);via.SetViaType(p.VIATYPE_THROUGH);via.SetNet(pad.GetNet());board.Add(via)
            t=p.PCB_TRACK(board);t.SetStart(pad.GetPosition());t.SetEnd(point(q));t.SetWidth(p.FromMM(.2));t.SetLayer(p.B_Cu);t.SetNet(pad.GetNet());board.Add(t)
            copper.extend([(q,q,.6,net),(start,q,.2,net)])
            via_positions.append(q)
            return {'reference':f.GetReference(),'pad':pad.GetNumber(),'net':net,'via_mm':q}
    return None
escaped=[];pending=[]
for f,pad,_ in pads:
    if pad.GetNetname() not in ('GND','+3V3'):continue
    if args.two_layer and pad.GetNetname()=='+3V3':continue
    result=escape(f,pad)
    if result:escaped.append(result)
    else:pending.append([f.GetReference(),pad.GetNumber(),pad.GetNetname()])
# Preserve the searched escape positions, then widen the module bypass paths.
# This is not a continuous-current rating; native DRC remains an acceptance gate.
widened=0
for f,pad,_ in pads:
    if f.GetReference() not in ('U1','C1','C2') or pad.GetNetname() not in ('GND','+3V3'):continue
    for track in board.GetTracks():
        if track.GetClass()=='PCB_TRACK' and track.GetStart()==pad.GetPosition() and track.GetNetname()==pad.GetNetname() and track.GetWidth()<p.FromMM(.4):
            track.SetWidth(p.FromMM(.4));widened+=1
planes=[('GND',p.F_Cu),('GND',p.B_Cu)] if board.GetCopperLayerCount()==2 else [('GND',p.In1_Cu),('+3V3',p.In2_Cu)]
if board.GetCopperLayerCount()==6:planes.append(('GND',p.In4_Cu))
for net,layer in planes:
    zone=p.ZONE(board);zone.SetLayer(layer);zone.SetNet(board.FindNet(net));zone.SetLocalClearance(p.FromMM(.2));zone.SetMinThickness(p.FromMM(.2));zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    poly=zone.Outline();poly.NewOutline()
    for x,y in outline:poly.Append(p.FromMM(x),p.FromMM(y))
    board.Add(zone)
board.BuildConnectivity();p.ZONE_FILLER(board).Fill(board.Zones())
output=V/args.output;p.SaveBoard(str(output),board)
shutil.copy2(HW/'popcalc.kicad_pro',output.with_suffix('.kicad_pro'))
output.with_suffix('.fanout.json').write_text(json.dumps({'escaped':escaped,'remaining':pending,'module_bypass_necks_widened':widened,'caveat':'Module/C1/C2 necks 0.40 mm, other short support escapes 0.20 mm. No full-load current rating; regulator/charger/pack sources remain unplaced and unqualified.'},indent=2)+'\n')
print(len(escaped),'plane escapes;',len(pending),'remaining,',len(planes),'filled candidate planes')
