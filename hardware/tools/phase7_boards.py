"""KiCad Python: conditional board candidates derived from Phase 5 CAD coordinates.

No invented component lands, connector pads or tracks. Regeneration replaces only
these engineering-preview boards; do not run over subsequent manual layout work.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import csv,json,hashlib
import pcbnew as p
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase7'
P=json.loads((HW/'mechanical/cad/parameters.json').read_text())
C=json.loads((V/'connectivity.json').read_text())
LIB=Path(r'C:\Users\michael\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints')
def pt(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def mm(x):return p.ToMM(x)
def text(board,s,x,y,size=1):
    t=p.PCB_TEXT(board);t.SetText(s);t.SetPosition(pt(x,y));t.SetTextSize(pt(size,size));t.SetTextThickness(p.FromMM(.15));t.SetLayer(p.Dwgs_User);board.Add(t)
def line(board,a,b,layer=p.Edge_Cuts):
    s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(pt(*a));s.SetEnd(pt(*b));s.SetWidth(p.FromMM(.05 if layer==p.Edge_Cuts else .1));s.SetLayer(layer);board.Add(s)
def rectangle(board,b,label):
    x,y,z,w,h,d=b
    q=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
    for a,c in zip(q,q[1:]+q[:1]):line(board,a,c,p.Dwgs_User)
    text(board,label,x+w/2,y+h/2,.65)
def keepout(board,q):
    z=p.ZONE(board);z.SetIsRuleArea(True);z.SetLayerSet(board.GetEnabledLayers() & p.LSET.AllCuMask())
    z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowCopperPour(True);z.SetDoNotAllowPads(True)
    o=z.Outline();o.NewOutline()
    for x,y in q:o.Append(p.FromMM(x),p.FromMM(y))
    board.Add(z)
def place(board,ref,x,y,rotation=0,back=False):
    c=C[ref];a,b=c['footprint'].split(':',1)
    lib=HW/'libraries/footprints/popcalc.pretty' if a=='popcalc' else LIB/(a+'.pretty')
    f=p.FootprintLoad(str(lib),b);assert f,ref
    f.SetFPID(p.LIB_ID(a,b))
    if ref.startswith('TP'):f.SetAttributes(f.GetAttributes() & ~p.FP_EXCLUDE_FROM_BOM)
    for key,value in c.get('fields',{}).items():
        field=p.PCB_FIELD(f,p.FIELD_T_USER,key);field.SetText(value);field.SetVisible(False);f.Add(field)
    f.SetReference(ref);f.SetValue(c['value']);f.SetPosition(pt(x,y));f.SetOrientationDegrees(rotation)
    board.Add(f)
    if back:f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    for pad in f.Pads():
        n=c['pins'].get(pad.GetNumber())
        if n:pad.SetNet(board.FindNet(n))
    return f
def main(include_switches=False,route_switch_ties=False):
    # The main union of overlapping edge notches is explicitly constructed from
    # parameter coordinates, then the CAD integration checks its area/shape.
    x,y,z,w,h,t=P['main_pcb']['box'];cx,cy,cw,ch=P['main_pcb']['camera_notch'];fx,fy,fw,fh=P['main_pcb']['flex_notch'];kx,ky,kw,kh=P['main_pcb']['key_flex_notch']
    main=[(x,y),(cx,y),(cx,cy+ch),(fx,cy+ch),(fx,fy+fh),(x+w,fy+fh),(x+w,ky),(kx,ky),(kx,y+h),(x,y+h)]
    x,y,z,w,h,t=P['keyboard']['pcb']
    key=[(x,y),(78,y),(78,68.2),(x+w,68.2),(x+w,y+h),(x,y+h)]
    boards={'main':(main,P['main_pcb']['box'],6,HW/'popcalc.kicad_pcb'),
            'keyboard':(key,P['keyboard']['pcb'],4,HW/'pcb/popcalc-keyboard.kicad_pcb')}
    for name,box in [('usb',P['usb']['daughterboard']),('service',P['service']['board'])]:
        x,y,z,w,h,t=box;boards[name]=([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],box,4,HW/f'pcb/popcalc-{name}.kicad_pcb')
    result={'status':'ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE','coordinate_transform':'KiCad X=device X; KiCad Y=device Y, mm, origin device top-left; front copper faces decreasing device Z','boards':{},'unplaced_references':[]}
    placed=set()
    for name,(outline,box,layers,path) in boards.items():
        b=p.BOARD();b.SetCopperLayerCount(layers);b.GetDesignSettings().SetBoardThickness(p.FromMM(box[5]))
        for n in sorted({n for c in C.values() for n in c['pins'].values()}):b.Add(p.NETINFO_ITEM(b,n))
        for a,c in zip(outline,outline[1:]+outline[:1]):line(b,a,c)
        text(b,'ENGINEERING PREVIEW - NOT RELEASED FOR MANUFACTURE',47.5,184,1.2)
        text(b,f'{name}: conditional engineering; no power/high-speed release',47.5,187,1)
        heights={}
        if name=='main':
            mb=P['module']['box'];place(b,'U1',mb[0]+12.5,mb[1]+12.5,back=True);heights['U1']=[mb[2],mb[2]+mb[5]]
            for i,xx in enumerate([39,44,49,54,59],9):
                ref=f'TP{i}';place(b,ref,xx,61,back=True);heights[ref]=[8.2,8.2]
            rectangle(b,[36,37,8.2,17,21,2.3],'POWER RESERVED: lands unqualified')
            rectangle(b,[71.4,28.5,8.2,5.6,14.1,2],'LCD MATE: unqualified')
            rectangle(b,[77.7,50,8.2,12.1,5.6,2],'16way FFC candidate')
        elif name=='keyboard':
            for k in csv.DictReader((HW/'mechanical/key-coordinates-hothmi.csv').open()):
                cx=float(k['x'])+float(k['width'])/2;cy=float(k['y'])+float(k['height'])/2;wid=float(k['width'])
                s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_CIRCLE);s.SetCenter(pt(cx,cy));s.SetEnd(pt(cx+wid/2,cy));s.SetWidth(p.FromMM(.1));s.SetLayer(p.Dwgs_User);b.Add(s)
                text(b,k['switch'],cx,cy,.65)
                dx=6.2 if cx>80 and wid==9 else 7.2 if wid==11 else 7
                place(b,k['diode'],cx+dx,cy,90);heights[k['diode']]=[1.6,3.0]
                if include_switches:
                    place(b,k['switch'],cx,cy);heights[k['switch']]=[2.15,3.0]
                    if route_switch_ties:
                        # A/A' and B/B' paired terminals: stay outside the
                        # manufacturer's central no-copper/no-via region.
                        for sign,pin in [(-1,'1'),(1,'2')]:
                            points=[(cx-1.475,cy+sign*.9),(cx-1.475,cy+sign*1.6),(cx+1.475,cy+sign*1.6),(cx+1.475,cy+sign*.9)]
                            for a,c in zip(points,points[1:]):
                                track=p.PCB_TRACK(b);track.SetStart(pt(*a));track.SetEnd(pt(*c));track.SetWidth(p.FromMM(.2));track.SetLayer(p.F_Cu);track.SetNet(b.FindNet(C[k['switch']]['pins'][pin]));b.Add(track)
            rectangle(b,[77.7,68.5,4.6,12.1,5.6,2],'FFC connector not selected')
            # Battery is behind this board, not a two-dimensional all-layer ban.
            rectangle(b,P['battery']['box'],'BATTERY REAR: no rear components here')
        elif name=='usb':rectangle(b,P['usb']['body'],'USB connector envelope only')
        else:rectangle(b,P['service']['controls'],'SW50-53 envelopes only')
        path.parent.mkdir(exist_ok=True)
        p.SaveBoard(str(path),b)
        # Reopen native output: positions, pad nets and outlines are actual file data.
        r=p.LoadBoard(str(path));fps=[]
        for f in r.GetFootprints():
            ref=f.GetReference();placed.add(ref);bb=f.GetBoundingBox(False,False)
            fps.append({'reference':ref,'footprint':C[ref]['footprint'],'x':mm(f.GetPosition().x),'y':mm(f.GetPosition().y),'rotation':f.GetOrientationDegrees(),'side':'B' if f.GetLayer()==p.B_Cu else 'F','bbox_xy':[mm(bb.GetX()),mm(bb.GetY()),mm(bb.GetWidth()),mm(bb.GetHeight())],'z_interval':heights[ref], 'pad_count':len(list(f.Pads()))})
        segments=[[[mm(s.GetStart().x),mm(s.GetStart().y)],[mm(s.GetEnd().x),mm(s.GetEnd().y)]] for s in r.GetDrawings() if s.GetLayer()==p.Edge_Cuts]
        result['boards'][name]={'file':str(path.relative_to(HW)),'box':box,'outline':outline,'native_edge_segments':segments,'copper_layers':layers,'footprints':fps,'tracks':len(list(r.GetTracks())),'zones':r.GetAreaCount(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        path.with_suffix('.kicad_dru').write_text('(version 1)\n# Assumed engineering minima; NOT a fabrication quote or impedance calculation.\n(rule "Preview clearance" (constraint clearance (min 0.2mm)))\n(rule "Preview track minimum" (constraint track_width (min 0.2mm)))\n(rule "Preview via diameter" (constraint via_diameter (min 0.6mm)))\n(rule "Preview drill" (constraint hole_size (min 0.3mm)))\n(rule "Preview edge clearance" (constraint edge_clearance (min 0.25mm)))\n')
    result['unplaced_references']=sorted(set(C)-placed)
    (V/'native-board-manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'boards':4,'placed':len(placed),'unplaced':len(result['unplaced_references']),'tracks':sum(b['tracks'] for b in result['boards'].values()),'zones':0}))
if __name__=='__main__':main()
