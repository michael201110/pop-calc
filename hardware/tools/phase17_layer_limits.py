"""Prepare <=4-layer candidates without changing poses/nets or any enclosure.

Run with KiCad Python. Native DRC and explicit acceptance are separate gates.
Main uses F/B signals, In1 GND, In2 +3V3. Unrouted small boards default to two.
"""
from pathlib import Path
import hashlib
import json
import shutil
import pcbnew as p

HW=Path(__file__).resolve().parents[1];V=HW/'rev1/phase17/layer-study'
def replace_stack(text,count):
    start=text.find('(stackup')
    if start>=0:
        depth=0;quoted=False;escaped=False
        for i in range(start,len(text)):
            char=text[i]
            if escaped:escaped=False;continue
            if char=='\\' and quoted:escaped=True;continue
            if char=='"':quoted=not quoted
            if quoted:continue
            depth+=(char=='(')-(char==')')
            if not depth:text=text[:start]+text[i+1:];break
    names=['F.Cu',*(['In1.Cu','In2.Cu'] if count==4 else []),'B.Cu']
    dielectric=[.18,1.08,.18] if count==4 else [1.51]
    rows=[('F.Mask','Top Solder Mask',.01)]
    for i,name in enumerate(names):
        rows.append((name,'copper',.035))
        if i<len(dielectric):rows.append((f'dielectric {i+1}','core' if i==len(dielectric)//2 else 'prepreg',dielectric[i]))
    rows.append(('B.Mask','Bottom Solder Mask',.01));assert abs(sum(r[2] for r in rows)-1.6)<1e-8
    block='(stackup '+''.join(f'(layer "{name}" (type "{kind}") (thickness {d}))' for name,kind,d in rows)+')'
    return text.replace('(setup','(setup '+block,1),rows
def prepare():
    from retired_split_design import require_split_design
    require_split_design()
    records={}
    for name,source,count in [('main',HW/'popcalc.kicad_pcb',4),('usb',HW/'pcb/popcalc-usb.kicad_pcb',2),('service',HW/'pcb/popcalc-service.kicad_pcb',2)]:
        board=p.LoadBoard(str(source));moved=0
        if name=='main':
            for track in board.GetTracks():
                if track.GetClass()=='PCB_TRACK' and track.GetLayer()==p.In3_Cu:track.SetLayer(p.F_Cu);moved+=1
            for zone in list(board.Zones()):
                if zone.GetLayer()==p.In4_Cu:board.Delete(zone)
        board.SetCopperLayerCount(count)
        output=V/f'{name}-{count}-layer.kicad_pcb';p.SaveBoard(str(output),board)
        text,stack=replace_stack(output.read_text(encoding='utf8'),count);output.write_text(text,encoding='utf8')
        board=p.LoadBoard(str(output));board.BuildConnectivity()
        if board.GetAreaCount():p.ZONE_FILLER(board).Fill(board.Zones())
        assert board.GetCopperLayerCount()==count
        p.SaveBoard(str(output),board)
        pro=HW/'popcalc.kicad_pro' if name=='main' else source.with_suffix('.kicad_pro')
        shutil.copy2(pro,output.with_suffix('.kicad_pro'))
        if source.with_suffix('.kicad_dru').exists():shutil.copy2(source.with_suffix('.kicad_dru'),output.with_suffix('.kicad_dru'))
        records[name]={'source':str(source.relative_to(HW)),'before_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'candidate':str(output.relative_to(HW)),'candidate_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'copper_layers':count,'stack':stack,'moved_signal_segments':moved,'canonical_modified':False}
    (V/'layer-limit-candidates.json').write_text(json.dumps(records,indent=2)+'\n')
    print('Prepared main4 / USB2 / service2 candidates; canonical unchanged pending native DRC')

if __name__=='__main__':prepare()
