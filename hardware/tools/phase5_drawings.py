"""Editable dimensioned engineering SVGs and print pack from Phase 5 CAD data.

Budget sections deliberately use envelope rectangles; exact solid section curves
are exported separately by cad/model.py. Does not change key geometry or KiCad.
"""
from pathlib import Path
import json
import csv
import xml.etree.ElementTree as ET
from display_reset import SVG

HW=Path(__file__).resolve().parents[1]
OUT=HW/'mechanical/phase5'
CAD=HW/'mechanical/cad'
P=json.loads((CAD/'parameters.json').read_text())


def sheet(name,title,w=297,h=210):
    s=SVG(w,h,title);s.text(10,12,'pop!calc / Phase 5 / '+title,4)
    s.text(10,19,'CONDITIONAL engineering study / mm / no physical testing / body 95 W x 180 H x 14 D',2.7)
    return s


def scale(s,x,y,length=100,label='100 mm / print actual size'):
    s.line(x,y,x+length,y);s.line(x,y-1,x,y+1);s.line(x+length,y-1,x+length,y+1)
    s.text(x,y+5,label,2.6)


def save(s,name):
    path=OUT/name;s.save(path);return path


def plan():
    s=sheet('plan','Preliminary internal plan / 1:1',210,297)
    ox,oy=22,31
    s.rect(ox,oy,95,180,'#f4f5f5')
    s.rect(ox+1,oy+1,93,177,stroke='#9babb0',dashed=True)
    s.rect(ox+4.095,oy+10,86.81,51.52,stroke='#a3b6bd',dashed=True)
    s.rect(ox+5,oy+14,85,49,stroke='#49815d',dashed=True)
    for x in [1.5,92]:s.rect(ox+x,oy+2,1.5,173,'#b2b8bd')
    # Main-board notches remain visible as separate boundary callouts.
    s.rect(ox+49,oy+14,41,17,fill='#fff4f0',stroke='#be7a65',dashed=True)
    s.rect(ox+77,oy+28,13,16.5,fill='#fff8dc',stroke='#b08a39',dashed=True)
    s.rect(ox+8,oy+31,25,25,'#d5d2bd')
    s.text(ox+10,oy+39,'P4 module',2.8);s.text(ox+10,oy+44,'25 x 25',2.8);s.text(ox+10,oy+49,'z8.3-11.8',2.4)
    s.rect(ox+36,oy+37,17,21,'#d7e7d6')
    s.text(ox+37,oy+44,'Power',2.5);s.text(ox+37,oy+49,'allowance',2.1)
    s.rect(ox+59,oy,26,24,'#f3d2d2');s.text(ox+60,oy+7,'Camera',2.8);s.text(ox+60,oy+12,'26 x 24 x 6',2.4);s.text(ox+60,oy+17,'UNSELECTED',2.3)
    s.rect(ox+50,oy+3,5.5,27,stroke='#c58181',dashed=True)
    s.text(ox+6,oy+21,'Main PCB z6.6-8.2',2.7)
    s.rect(ox+71.4,oy+28.5,5.6,14.1,'#e9d3a8')
    s.rect(ox+77.7,oy+50,12.1,5.6,'#e9d3a8')
    s.rect(ox+78,oy+57,12,11.5,stroke='#b08a39',dashed=True)
    s.rect(ox+5,oy+64,85,106,stroke='#517e61',dashed=True)
    s.text(ox+8,oy+80,'Keyboard PCB: floating',2.8)
    s.rect(ox+14,oy+86,60,80,stroke='#8a9ba6',dashed=True)
    s.rect(ox+17,oy+88,52,72,'#d8e5f0')
    for i,line in enumerate(['Battery procurement limit','52 W x 72 L x 5.3 T','+0.7 swelling allowance','+0.2 insulation each face','Open pan beneath battery','No selected pack / NTC yet']):
        s.text(ox+19,oy+98+i*6,line,2.6)
    s.rect(ox+75,oy+92,11,22,'#efe0c2');s.text(ox+76,oy+100,'Wire',2.4);s.text(ox+76,oy+105,'pocket',2.4)
    s.rect(ox+30,oy+163,36,14.5,'#d7e7d6')
    s.rect(ox+42.5,oy+169.5,10,8.5,'#b9c3c8')
    s.rect(ox+68,oy+166,13,10,'#ead4aa');s.text(ox+69,oy+170,'Service',2.1);s.text(ox+69,oy+174,'SW50-53',1.8)
    s.rect(ox+7,oy+174,22,4,stroke='#a578bd',dashed=True)
    s.text(130,45,'Rear plan / front omitted',3)
    for i,line in enumerate(['Dashed LCD: rigid body max','Different z layers overlap in XY','Camera behind upper LCD','Main board notch is necessary','Tail folds into right pocket','Keyboard matrix uses16-way FPC','Rear pan has battery window','RF allocation at dielectric cap','No board outline is final','No tracks have been routed']):s.text(130,54+i*7,line,2.5)
    for i,line in enumerate(['Full z budgets: internal-stackup.md','All footprints,flex shapes and latches remain provisional.','Main PCB notches and carrier windows are required in this model.','Dimensions are allocations unless identified as manufacturer maxima.']):s.text(12,235+i*6,line,2.7)
    scale(s,12,279)
    return save(s,'internal-placement.svg')


def sections():
    s=sheet('sections','Five local z-budget sections / 2:1',420,297)
    cases=[
      ('Display',8,64,[(.1,.9,9.2,62.2,'Lens'),(1.15,4.95,10,61.52,'LCD max'),(6.6,8.2,14,63,'PCB'),(8.2,10.5,37,58,'Power')],['Lens0.1-0.9 / LCD1.15-4.95','Main PCB6.6-8.2','Recessed frame reaches6.30','Frame-to-PCB gap0.30']),
      ('Keyboard',65,78,[(.1,1.3,66.52,75.52,'Cap'),(1.3,1.8,66.12,75.92,'Flange'),(1.8,2.05,70.17,71.87,'Stem'),(2.15,3,69.52,72.52,'Switch'),(3,4.6,64,170,'PCB')],['9mm round cap at fixed centre','Switch max+solder0.85','PCB3.0-4.6 / recessed4.2-5.8','Gap/plunger compliance TBD']),
      ('P4 module',30,57,[(.1,.9,9.2,62.2,'Lens'),(1.15,4.95,10,61.52,'LCD'),(6.6,8.2,14,63,'PCB'),(8.3,11.8,31,56,'Module'),(12.4,13,1.5,176.5,'Pan')],['Module3.30nom+0.20 assumed','0.10 solder allocation','Module rear11.80','Pan clearance0.60']),
      ('Battery',86,162,[(3,4.6,64,170,'Key PCB'),(6.3,6.5,88,160,'Insulation'),(6.5,11.8,88,160,'Pack max'),(11.8,12.5,88,160,'Swelling'),(12.5,12.7,88,160,'Insulation')],['Finished pack max5.30','Swelling reserve0.70','Rear insulation through12.70','Rear wall13.20:gap0.50']),
      ('Camera',-12,29,[(1.15,4.95,10,61.52,'LCD'),(6.6,12.6,0,24,'Camera'),(6.5,12.9,24.2,27,'Guide base')],['26W x24H x6D allocation','Moves12mm upward','Guide rear12.90 / gap0.30','No sensor/lens/FPC selected'])]
    colors=['#d7e7ef','#a6c7d4','#bdd6bd','#ead4aa','#d8c5d9']
    for idx,(name,y0,y1,layers,notes) in enumerate(cases):
        x=12+idx*80;px=x+8;py=36;sc=2
        s.text(x,28,name,3.5)
        h=(y1-y0)*sc
        for z in [0,14]:s.line(px+z*sc,py,px+z*sc,py+h)
        # Continuous rear wall only where body exists; front openings omitted.
        s.rect(px+13.2*sc,py+(max(y0,0)-y0)*sc,.8*sc,(y1-max(y0,0))*sc,'#c5cbd0')
        for j,(za,zb,ya,yb,label) in enumerate(layers):
            lo,hi=max(ya,y0),min(yb,y1)
            if hi<=lo:continue
            s.rect(px+za*sc,py+(lo-y0)*sc,(zb-za)*sc,(hi-lo)*sc,colors[j%len(colors)])
        if name=='Camera':s.rect(px+6.6*sc,py+(0-y0-12)*sc,6*sc,24*sc,stroke='#bd6666',dashed=True)
        if name=='Keyboard':
            s.rect(px+4.2*sc,py,1.6*sc,h,stroke='#b77e2e',dashed=True)
        s.text(px,py-3,'front z0',2.4);s.text(px+29,py-3,'rear14',2.4)
        s.line(px,194,px+28,194);s.text(px,200,'14mm depth / drawn2:1',2.4)
        for j,n in enumerate(notes):s.text(x,210+j*6,n,2.6)
    for i,line in enumerate(['Rectangles show local maximum/allocated layer envelopes; front openings and small profiles omitted here.',
       'Exact solid cuts: cad/exports/section-*-native.svg. Native CAD projections are auto-scaled; source solids govern geometry.',
       'The battery and camera require open pan windows. Retraction and flex motion,not seated sum alone,govern fit.',
       'No component tolerance is invented: 0.20mm module allowance,swelling,gaskets and carrier dimensions remain design assumptions.']):s.text(12,250+i*6,line,2.8)
    scale(s,12,282,28,'14 mm actual dimension / diagram scale2:1')
    return save(s,'sections.svg')


def insertion():
    s=sheet('insertion','Cartridge insertion sequence / diagram scale1:2',420,297)
    for i,(offset,title) in enumerate([(120,'1 / carriers recessed'),(0,'2 / fully inserted'),(0,'3 / seat and retain')]):
        x=40+i*130;y=33;q=.5
        s.text(x,27,title,3)
        s.rect(x,y,95*q,178*q,'#f0f2f3')
        s.rect(x+1*q,y+1*q,93*q,177*q,stroke='#8b9ca5',dashed=True)
        s.rect(x+1.5*q,y+(1.5+offset)*q,92*q,175*q,'none','#468269',dashed=True)
        if offset:s.line(x+60,y+130,x+60,y+80)
        s.text(x,195,'z recess = '+('0, on hard stops' if i==2 else '1.2mm'),3)
    for i,line in enumerate(['End cap removed for insertion. Camera latched flush. No carrier cable is plugged inside the closed sleeve.',
       'Rigid solids checked at12 offsets,7 seating positions and7 camera strokes. Nominal samples have no intersections.',
       'Analytic front corridor: recessed cap/lens z1.30 > inner face1.00; rear pan13.00 < inner rear13.20.',
       'Actual flex loops,cam followers,coated tolerances and full-length bow still need prototype qualification.']):s.text(12,220+i*7,line,3)
    return save(s,'cartridge-insertion.svg')


def seating():
    s=sheet('seating','Keyboard and display seating / local diagram8:1')
    q=8
    for i,recess in enumerate([1.2,0]):
        cx=74+i*135;y=40;z=lambda v:y+q*v
        s.text(cx-40,29,'Recessed for slide' if recess else 'Seated / datum located',3.5)
        # Front wall split by the9.4mm aperture.
        s.rect(cx-51,z(0),13.4,q,'#bfc7cb');s.rect(cx+37.6,z(0),13.4,q,'#bfc7cb')
        s.rect(cx-36,z(.1+recess),72,1.2*q,'#edf0f1')
        s.rect(cx-39.2,z(1.3+recess),78.4,.5*q,'#d4dee2')
        s.rect(cx-6.8,z(1.8+recess),13.6,.25*q,'#d4dee2')
        s.rect(cx-12,z(2.15+recess),24,.85*q,'#ead4aa')
        s.rect(cx-48,z(3+recess),96,1.6*q,'#b8d4bd')
        s.text(cx-48,105,'Cap9 / aperture9.4 / flange9.8mm',2.6)
        s.text(cx-48,111,'Cap/switch/PCB move as one carrier',2.6)
    # Ramp diagram uses the same8:1 scaling.
    x,y=20,154
    s.items.append(f'<path d="M{x},{y} L{x+64},{y} L{x+64},{y-9.6} Z" fill="#e4d6ba" stroke="#806b43" stroke-width=".3"/>')
    s.text(95,148,'8mm actuator stroke /1.2mm rise /8.53 degrees',3)
    s.text(95,155,'12N assumed preload,mu0.15 ->3.68N ideal input',2.8)
    s.text(95,162,'Return springs,followers,dwell and overload stops not final',2.8)
    for i,line in enumerate(['A: guided cam carriers recommended for a coupon prototype. Positive retention; glass seats independently on gasket.',
       'B: sleeve-retained floating carriers avoid lift but need in-sleeve service and docking; not all electronics leave together.',
       'Switch operating travel0.15mm is NOT the1.2mm service seating motion. Plunger gap and overtravel remain unqualified.',
       'Do not force caps into misaligned holes or use the battery as a reaction surface. All49 approved centres remain unchanged.']):s.text(10,177+i*6,line,2.6)
    return save(s,'keypad-seating.svg')


def exploded():
    s=sheet('exploded','Exploded solid model / not to print scale',420,297)
    source=(CAD/'exports/exploded-native.svg').read_text()
    content=source[source.index('<g '):source.rindex('</svg>')]
    s.items.append('<g transform="translate(78.75 28) scale(0.2625)">'+content+'</g>')
    for i,line in enumerate(['Actual CAD solids separated for inspection; offsets are presentation transforms,not assembly trajectories.',
       'Sleeve displaced left; floating display/key carriers toward front; frame/boards/battery toward rear; end cap separated.',
       'Source/parameters and10 reimported STEP files: hardware/mechanical/cad/.',
       'Camera,battery,connectors,PCBs and power blocks remain labelled placeholders. Cam linkage and fastener detail incomplete.']):s.text(12,249+i*6,line,2.9)
    return save(s,'exploded-assembly.svg')


def main():
    OUT.mkdir(exist_ok=True)
    front=OUT/'front-orthographic.svg'
    text=(HW/'mechanical/front-hothmi-1to1.svg').read_text().replace('Phase 4 display reset','Phase 5 approved front')
    text=text.replace('Documented fallback; timing / stock to confirm','Two-lane reference verified; sample revision / bend limits pending')
    text=text.replace('Solid grey = complete LCD / bonded glass; blue = active pixels.','Grey = LCD; outer fine outline = proposed88.8 x53.4 lens aperture.')
    text=text.replace('</svg>','<rect x="60.6" y="49" width="88.8" height="53.4" fill="none" stroke="#627d8b" stroke-width=".2"/></svg>')
    front.write_text(text,encoding='utf-8')
    paths=[front,plan(),sections(),insertion(),seating(),exploded()]
    import pymupdf
    pdf=pymupdf.open();preview=HW/'validation/previews';preview.mkdir(exist_ok=True)
    for i,path in enumerate(paths):
        svg=pymupdf.open(path);d=pymupdf.open('pdf',svg.convert_to_pdf());pdf.insert_pdf(d)
        d[0].get_pixmap(matrix=pymupdf.Matrix(1.25,1.25)).save(preview/f'phase5-{i+1}.png')
    dest=HW.parent/'output/pdf/popcalc-phase5-engineering.pdf'
    pdf.save(dest,deflate=True)
    print('Generated',len(paths),'SVG sheets and',dest)


if __name__=='__main__':main()
