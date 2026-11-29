"""Manufacturer-derived EVP0AFB65 lands; no change to key centres or circuits.

Panasonic ANCTB15E 202507 page4: A/A' tied, B/B' tied. Repeated
pad1=A/A', pad2=B/B' maps the existing two-terminal switch symbol.
"""
from pathlib import Path
import json
import sexpdata as sx
HW=Path(__file__).resolve().parents[1]
name='SW_Panasonic_EVP0AFB65_3x2.6mm'
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
fp=['(footprint "'+name+'" (version 20241229) (generator "popcalc") (layer "F.Cu") (attr smd)',
 '(descr "Panasonic ANCTB15E 202507 p4; 3.5/2.4 X and 2.4/1.2 Y land extents; A-Aprime=1 B-Bprime=2; central no copper/vias")',
 '(property "Reference" "SW?" (at 0 -2.4) (layer "F.SilkS") (effects (font (size 0.7 0.7))))',
 '(property "Value" "EVP0AFB65" (at 0 2.4) (layer "F.Fab") (effects (font (size 0.7 0.7))))',
 '(fp_rect (start -1.5 -1.3) (end 1.5 1.3) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -2 -1.55) (end 2 1.55) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_circle (center 0 0) (end 0.325 0) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))']
for y,n in [(-.9,1),(.9,2)]:
    for x in [-1.475,1.475]:fp.append(f'(pad "{n}" smd rect (at {x} {y}) (size 0.55 0.6) (layers "F.Cu" "F.Paste" "F.Mask"))')
fp.append('(zone (net 0) (net_name "") (layer "F.Cu") (hatch edge 0.3) (connect_pads (clearance 0)) (min_thickness 0.25) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.3) (thermal_bridge_width 0.3)) (polygon (pts (xy -0.8 -1.3) (xy 0.8 -1.3) (xy 0.8 1.3) (xy -0.8 1.3))))')
fp.append(')');(HW/f'libraries/footprints/popcalc.pretty/{name}.kicad_mod').write_text('\n'.join(fp)+'\n')
path=HW/'schematics/keypad.kicad_sch';d=sx.loads(path.read_text(encoding='utf8'));count=0
for s in d:
    if tag(s)!='symbol':continue
    props={p[1]:p for p in s if tag(p)=='property'};ref=props['Reference'][2]
    if ref.startswith('SW') and 1<=int(ref[2:])<=49:
        props['Footprint'][2]='popcalc:'+name
        if 'MPN' in props:props['MPN'][2]='EVP0AFB65'
        else:s.append(sx.loads('(property "MPN" "EVP0AFB65" (at 0 0 0) (effects (font (size 1 1)) hide))'))
        count+=1
assert count==49;path.write_text(sx.dumps(d)+'\n',encoding='utf8')
(HW/'validation/phase8/switch-land-review.json').write_text(json.dumps({'part':'EVP0AFB65','source':'Panasonic ANCTB15E 202507 physical p4','body_mm':[3,2.6],'height_mm':[.55,.75],'height_note':'0.65 nominal with general dimensional tolerance +/-0.1; solder additional; the +0.15/-0.1 callout belongs to terminal width, not body height','pad_mm':[.55,.6],'pad_centres_mm':[[x,y] for y in [-.9,.9] for x in [-1.475,1.475]],'pairing':'A/Aprime=pad1; B/Bprime=pad2','central_top_copper_via_keepout_mm':[1.6,2.6],'force_N':1.6,'life_cycles':500000,'switches_assigned':count,'status':'Land geometry reviewed; sample travel/force/keycap/preload and solder thickness remain conditional'},indent=2)+'\n')
print('49 switch footprints assigned; connectivity and physical key centres unchanged')
