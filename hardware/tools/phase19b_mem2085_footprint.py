"""Transcribe selected GCT socket lands; assign only J5, never place the PCB.

PDF vector coordinates are an independent check of the dimension transcription.
No external enclosure geometry is created.
"""
from pathlib import Path
import hashlib,json,uuid
import pymupdf
import sexpdata as sx

H=Path(__file__).resolve().parents[1];V=H/'validation/phase19b'
pdf=H/'validation/phase19/mem2085-manufacturer-drawing.pdf'
page=pymupdf.open(pdf)[1];paths=page.get_drawings();matrix=page.rotation_matrix
# Drawing origin at P1 pad centre; X right/Y down in component-side view.
# A gap of1.70mm, not0.70mm, separates P4 and P5. CD is between P6 and P7.
signals=[('P1',0,130),('P2',-.7,124),('P3',-1.4,118),('P4',-2.1,112),
    ('P5',-3.8,106),('P6',-4.5,100),('CD',-5.2,94),('P7',-5.9,88),('P8',-6.6,82)]
ground=[(0,2.12,-6.72,1.3,1.0),(1,-8.48,-6.72,1.3,1.0),
    (2,-1.07,-7.02,1.4,.4),(6,-5.32,-7.02,1.4,.4),
    (10,2.57,-4.36,.4,1.2),(14,2.57,-1.76,.4,1.2),
    (18,-8.93,-4.36,.4,1.2),(22,-8.93,-1.76,.4,1.2),
    (26,2.12,.54,1.3,1.4),(32,-8.66,.54,.95,1.4)]
# Overall11.90mm land extent is explicitly dimensioned. Recover PDF plotting
# scale, then check all nineteen rectangles against nominal dimensions.
scale=(383.52-245.94)/11.90
origin=(351.48,298.61)
pads=[];checks=[]
def check(index,x,y,w,h,number):
    d=paths[index];assert len(d['items'])==1 and d['items'][0][0]=='re'
    r=d['rect']*matrix
    actual=[((r.x0+r.x1)/2-origin[0])/scale,((r.y0+r.y1)/2-origin[1])/scale,r.width/scale,r.height/scale]
    expected=[x,y,w,h];error=max(abs(a-b) for a,b in zip(actual,expected))
    assert error<.011,(index,actual,expected)
    pads.append((number,x,y,w,h));checks.append({'number':number,'source_path':index,'nominal_mm':expected,'vector_mm':actual,'max_difference_mm':error})
for number,x,index in signals:check(index,x,0,.45,.70,number)
for index,x,y,w,h in ground:check(index,x,y,w,h,'GND')
assert len(pads)==19 and {p[0] for p in pads}=={'P1','P2','P3','P4','P5','P6','P7','P8','CD','GND'}
keep=paths[164]['rect']*matrix;assert abs(keep.width/scale-8.8)<.01 and abs(keep.height/scale-3.85)<.01
uid=lambda:str(uuid.uuid4())
text=['(footprint "MicroSD_GCT_MEM2085-00-115-00-A" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
    '(descr "Selected GCT MEM2085, manufacturer drawing A20Dec2022. P1-origin component-side view; 19 lands incl10 ground tabs. See phase19b land report. Card insertion clearance/assembly process remain qualification gates.")',
    '(tags "microSD GCT MEM2085 push-pull 1.15mm") (attr smd)',
    '(fp_text reference "REF**" (at -3.18 -8.2) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))',
    '(fp_text value "MEM2085-00-115-00-A" (at -3.18 2.6) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))']
for number,x,y,w,h in pads:
    text.append(f'(pad "{number}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .05))')
# Courtyard is land-envelope+0.25mm; moving card/insertion space is separately
# required in Fusion, not represented as a claim of package fit here.
for a,b in [((-9.38,-7.47),(3.02,-7.47)),((3.02,-7.47),(3.02,1.49)),((3.02,1.49),(-9.38,1.49)),((-9.38,1.49),(-9.38,-7.47))]:
    text.append(f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width .05) (type default)) (layer "F.CrtYd"))')
text.append('(fp_circle (center 0 1.1) (end .15 1.1) (stroke (width .12) (type default)) (fill none) (layer "F.SilkS"))')
# Manufacturer underside keepout: front-side copper/pads/vias/tracks forbidden.
text.append(f'(zone (net 0) (net_name "") (layer "F.Cu") (uuid "{uid()}") (hatch edge .5) (connect_pads (clearance 0)) (min_thickness .1) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap .3) (thermal_bridge_width .3)) (polygon (pts (xy -8.18 -5.4) (xy .62 -5.4) (xy .62 -1.55) (xy -8.18 -1.55))))')
text.append(')')
output=H/'libraries/footprints/popcalc.pretty/MicroSD_GCT_MEM2085-00-115-00-A.kicad_mod'
assert not output.exists(),'Do not overwrite a separately edited footprint'
output.write_text('\n'.join(text)+'\n',encoding='utf8')
path=H/'schematics/storage.kicad_sch';d=sx.loads(path.read_text(encoding='utf8'))
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
found=0
for sym in d:
    if tag(sym)!='symbol':continue
    props={x[1]:x for x in sym if tag(x)=='property'}
    if props.get('Reference',[None,None,None])[2]=='J5':
        assert props['Footprint'][2]=='';props['Footprint'][2]='popcalc:MicroSD_GCT_MEM2085-00-115-00-A';found+=1
assert found==1
for x in d:
    if tag(x)=='text':x[1]=x[1].replace('J5 exact footprint remains pending manufacturer land transcription; do not substitute another socket footprint.',
        'J5 exact manufacturer lands assigned; assembly process, card path and mechanical fit remain unqualified.')
path.write_text(sx.dumps(d)+'\n',encoding='utf8')
report={'part':'MEM2085-00-115-00-A','drawing':'GCT A20Dec2022 sheet2; component-side recommended layout',
    'source_url':'https://gct.co/files/drawings/mem2085.pdf','source_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
    'origin':'P1 centre, X right/Y down','physical_lands':19,'electrical_pad_names':sorted({p[0] for p in pads}),
    'vector_check_tolerance_mm':.011,'manufacturer_general_layout_tolerance_mm':.05,'pad_checks':checks,
    'front_copper_keepout_mm':[-8.18,-5.4,8.8,3.85],'mask_allowance_mm':.05,
    'process_status':'Mask expansion, 1:1 paste and land-envelope courtyard are initial process allowances; assembler/fabricator review required',
    'PCB_placement_modified':False,'physical_qualification':False}
(V/'mem2085-land-review.json').write_text(json.dumps(report,indent=2)+'\n')
print('Assigned selected socket land pattern:19 lands/10 electrical pad names, all compared to manufacturer vector geometry')
