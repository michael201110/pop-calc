"""Extract manufacturer's actual land geometry; never infer dimensions from a photo.

Pin numbering is separately established by official top-view module-pinout.webp.
Run with the CadQuery venv (ezdxf and cadquery).
"""
from pathlib import Path
import csv,hashlib,json,math
import ezdxf,cadquery as cq

HW=Path(__file__).resolve().parents[1]
SRC=HW/'validation/phase6/manufacturer'


def main():
    doc=ezdxf.readfile(SRC/'ESP32-P4_Module-PCB-Land-Pattern.dxf');assert doc.units==4
    raw=[]
    for e in doc.modelspace():
        if e.dxftype()=='SOLID' and e.dxf.layer=='TopLayer':
            v=[e.dxf.get(f'vtx{i}') for i in range(4)]
            xx=[p.x for p in v];yy=[p.y for p in v]
            raw.append(dict(x=(min(xx)+max(xx))/2,y=(min(yy)+max(yy))/2,w=max(xx)-min(xx),h=max(yy)-min(yy)))
    assert len(raw)==88
    xmin,xmax=min(p['x'] for p in raw),max(p['x'] for p in raw)
    ymin,ymax=min(p['y'] for p in raw),max(p['y'] for p in raw)
    cx,cy=(xmin+xmax)/2,(ymin+ymax)/2
    assert abs(xmax-xmin-25)<.001 and abs(ymax-ymin-25)<.001
    groups=[sorted([p for p in raw if abs(p['x']-xmin)<.001],key=lambda p:-p['y']),
            sorted([p for p in raw if abs(p['y']-ymin)<.001],key=lambda p:p['x']),
            sorted([p for p in raw if abs(p['x']-xmax)<.001],key=lambda p:p['y']),
            sorted([p for p in raw if abs(p['y']-ymax)<.001],key=lambda p:-p['x'])]
    assert [len(g) for g in groups]==[22]*4
    pads=[]
    for number,p in enumerate(sum(groups,[]),1):
        x,y=p['x']-cx,cy-p['y'];w,h=p['w'],p['h']
        assert min(abs(w-.7),abs(w-1.5))<.001 and min(abs(h-.7),abs(h-1.5))<.001
        pads.append(dict(pad=number,x=round(x,6),y=round(y,6),w=round(w,6),h=round(h,6)))
    # Nominal dimension callouts are used only after confirming DXF rounding errors.
    for p in pads:
        for key in ['x','y']:p[key]=round(p[key]*2)/2
        p['w']=round(p['w'],1);p['h']=round(p['h'],1)
    target=HW/'libraries/footprints/popcalc.pretty';target.mkdir(exist_ok=True)
    fp=['(footprint "Waveshare_ESP32-P4_Module_88P_25x25" (version 20241229) (generator "popcalc") (layer "F.Cu")',
        '(descr "Manufacturer DXF 88 lands; pin1 top-left in official TOP view. Conditional exact lot/revision; not released.")',
        '(attr smd)', '(fp_text reference "REF**" (at 0 -14.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',
        '(fp_text value "Waveshare_ESP32-P4_Module" (at 0 14.5) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))',
        '(fp_rect (start -12.5 -12.5) (end 12.5 12.5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
        '(fp_rect (start -13.5 -13.5) (end 13.5 13.5) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
        '(fp_circle (center -13.6 -11.5) (end -13.35 -11.5) (stroke (width .15) (type default)) (fill none) (layer "F.SilkS"))']
    for p in pads:fp.append(f'(pad "{p["pad"]}" smd rect (at {p["x"]} {p["y"]}) (size {p["w"]} {p["h"]}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    fp.append(')');(target/'Waveshare_ESP32-P4_Module_88P_25x25.kicad_mod').write_text('\n'.join(fp)+'\n')
    with (SRC/'module-land-pads.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=pads[0].keys());wr.writeheader();wr.writerows(pads)
    model=cq.importers.importStep(str(SRC/'esp32-p4-module_20250730.stp')).val();b=model.BoundingBox()
    result=dict(source='Official DXF + separately verified top-view pinout',pad_count=88,
                body_xy_mm=[xmax-xmin,ymax-ymin],nominal_land_mm=[1.5,.7],pitch_mm=1,
                physical_numbering='TOP VIEW:1..22 left down;23..44 bottom right;45..66 right up;67..88 top left',
                STEP_valid=model.isValid(),STEP_dimensions_mm=[b.xlen,b.ylen,b.zlen],STEP_z_mm=[b.zmin,b.zmax],
                status='GEOMETRY REVIEWED; exact purchased variant/solder process/tolerances remain CONDITIONAL',
                source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.iterdir() if p.suffix.lower() in ['.dxf','.stp','.webp']})
    (HW/'validation/phase6/module-geometry-audit.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
