"""Build the straight 40-way Focus host cable for the audited bench assembly."""
import json
from math import dist
from pathlib import Path

import pcbnew as p

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"hardware/focus-bench-cable"
BOARD=OUT/"popcalc-focus-bench-cable.kicad_pcb"
GROUNDS={6,7,9,14,15,16,17,18,19,20,23,26,29,37}
PAIRS={"DSI_CLK":(21,22),"DSI_DATA1":(24,25),"DSI_DATA0":(27,28)}
FAST={pin for pair in PAIRS.values() for pin in pair}
ARC_CORNERS=.20
X0,Y0=80.,50.
WIDTH,LENGTH=20.50,50.0
PROFILES=(("J1",Y0,1),("J2",Y0+LENGTH,-1))
PAD_PITCH=.50
FINGER_WIDTH=.35
FIRST_PIN=.50

def mm(v): return p.FromMM(v)

def point(x,y): return p.VECTOR2I(mm(x),mm(y))

def xpos(pin): return X0+FIRST_PIN+(pin-1)*PAD_PITCH

def add_net(board,name):
    net=p.NETINFO_ITEM(board,name)
    board.Add(net)
    return net

def segment(board,first,last,net,width,layer=p.F_Cu):
    if first==last:return
    track=p.PCB_TRACK(board)
    track.SetStart(point(*first))
    track.SetEnd(point(*last))
    track.SetLayer(layer)
    track.SetWidth(mm(width))
    track.SetNet(net)
    board.Add(track)

def edge(board,first,last):
    item=p.PCB_SHAPE(board)
    item.SetShape(p.SHAPE_T_SEGMENT)
    item.SetStart(point(*first))
    item.SetEnd(point(*last))
    item.SetWidth(mm(.05))
    item.SetLayer(p.Edge_Cuts)
    board.Add(item)

def arc(board,first,mid,last):
    item=p.PCB_SHAPE(board)
    item.SetShape(p.SHAPE_T_ARC)
    item.SetArcGeometry(point(*first),point(*mid),point(*last))
    item.SetWidth(mm(.05))
    item.SetLayer(p.Edge_Cuts)
    board.Add(item)

def outline(board):
    import math
    r=ARC_CORNERS
    x1,y1=X0+WIDTH,Y0+LENGTH
    a,b,c,d,e,f,g,h=((X0+r,Y0),(x1-r,Y0),(x1,Y0+r),(x1,y1-r),
                       (x1-r,y1),(X0+r,y1),(X0,y1-r),(X0,Y0+r))
    for u,v in ((a,b),(c,d),(e,f),(g,h)):edge(board,u,v)
    q=r*(1-1/math.sqrt(2))
    for u,pivot,v in ((b,(x1-q,Y0+q),c),(d,(x1-q,y1-q),e),
                      (f,(X0+q,y1-q),g),(h,(X0+q,Y0+q),a)):
        arc(board,u,pivot,v)

def fingers(board,nets,name,y,direction):
    p1=p.FOOTPRINT(board)
    p1.SetFPID(p.LIB_ID("popcalc_fpc","XF2M_40_flat_fingers"))
    p1.SetReference(name)
    p1.SetValue("XF2M 40P FPC fingers")
    p1.SetAttributes(p.FP_SMD)
    p1.SetPosition(point(X0+WIDTH/2,y+2.02*direction))
    p1.Reference().SetVisible(False)
    p1.Value().SetVisible(False)
    for i in range(1,41):
        pad=p.PAD(p1)
        pad.SetNumber(str(i))
        pad.SetAttribute(p.PAD_ATTRIB_SMD)
        pad.SetShape(p.PAD_SHAPE_RECT)
        pad.SetSize(point(FINGER_WIDTH,3.56))
        layers=p.LSET()
        layers.AddLayer(p.F_Cu)
        layers.AddLayer(p.F_Mask)
        pad.SetLayerSet(layers)
        pad.SetPosition(point(xpos(i),y+2.02*direction))
        pad.SetNet(nets[i])
        p1.Add(pad)
    board.Add(p1)

def ground_plane(board,ground):
    zone=p.ZONE(board)
    zone.SetLayer(p.B_Cu)
    zone.SetNet(ground)
    zone.SetZoneName("Reference plane")
    zone.SetLocalClearance(mm(.12))
    zone.SetMinThickness(mm(.15))
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    polygon=zone.Outline()
    polygon.NewOutline()
    for x,y in ((X0+.22,Y0+4.15),(X0+WIDTH-.22,Y0+4.15),
                (X0+WIDTH-.22,Y0+LENGTH-4.15),(X0+.22,Y0+LENGTH-4.15)):
        polygon.Append(mm(x),mm(y))
    board.Add(zone)

def main():
    b=p.BOARD()
    b.SetCopperLayerCount(2)
    b.GetDesignSettings().SetBoardThickness(mm(.12))
    outline(b)
    ground=add_net(b,"GND")
    special={pin:f"/{signal}{'-' if i==0 else '+'}" for signal,pins in PAIRS.items()
             for i,pin in enumerate(pins)}
    nets={n:ground if n in GROUNDS else add_net(b,special.get(n,f"/PIN_{n:02d}"))
          for n in range(1,41)}
    for reference,y,direction in PROFILES:fingers(b,nets,reference,y,direction)
    result={}
    for i,net in nets.items():
        x=xpos(i)
        y1,y2=Y0+2.02,Y0+LENGTH-2.02
        if i in FAST:
            shift=.10 if i in {pair[0] for pair in PAIRS.values()} else -.10
            points=[(x,y1),(x,Y0+4.80),(x+shift,Y0+5.30),
                    (x+shift,Y0+LENGTH-5.30),(x,Y0+LENGTH-4.80),(x,y2)]
            width=.12
        else:
            points=[(x,y1),(x,y2)]
            width=.20 if i in (8,36,39,40) else .14
        for a,c in zip(points,points[1:]):segment(b,a,c,net,width)
        result[i]={"net":net.GetNetname(),"length_mm":round(sum(dist(a,c) for a,c in zip(points,points[1:])),6)}
        if i in GROUNDS:
            offset=4.82 if i%2 else 5.50
            for y in (Y0+offset,Y0+LENGTH-offset):
                via=p.PCB_VIA(b)
                via.SetViaType(p.VIATYPE_THROUGH)
                via.SetLayerPair(p.F_Cu,p.B_Cu)
                via.SetPosition(point(x,y))
                via.SetDrill(mm(.20))
                for layer in (p.F_Cu,p.B_Cu):via.SetWidth(layer,mm(.40))
                via.SetNet(ground)
                b.Add(via)
    ground_plane(b,ground)
    b.BuildConnectivity()
    p.ZONE_FILLER(b).Fill(b.Zones())
    b.SetFileName(str(BOARD))
    p.SaveBoard(str(BOARD),b)
    OUT.joinpath("routing.json").write_text(json.dumps(
        {"pins":result,"pairs":PAIRS,"pair_gap_mm":.18,"pair_trace_width_mm":.12,
         "pair_skew_mm":{name:round(abs(result[pins[0]]["length_mm"]-result[pins[1]]["length_mm"]),8)
             for name,pins in PAIRS.items()}},indent=2)+"\n",encoding="ascii")
if __name__=="__main__":main()
