"""Phase 4 dimensioned studies; Python stdlib; no KiCad mutations.

SVG: x right, y down, z front-to-rear, all in millimetres.
DXF: same upper-left origin, y negated for conventional CAD Y-up.
These are procurement envelopes and kinematic studies, not production CAD.
"""
from pathlib import Path
from html import escape
import csv
import json
import math
import itertools

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'mechanical'
W,H,D=77.,162.,14.
PANELS={
 'reference':dict(model='HOTHMI H028A16 V2-1',w=69.2,h=50.,tol=.2,glass_w=69.1,glass_h=49.9,
                  depth=3.95,depth_max=4.25,aw=57.6,ah=43.2,ax=8.6,ay=3.4,res='320 x 240 / SPI'),
 'highres':dict(model='Tailor Pixels TTH288BVS-02C',w=72.8,h=54.8,tol=.05,glass_w=72.8,glass_h=54.8,
                depth=3.24,depth_max=3.44,aw=57.6,ah=43.2,ax=8.7,ay=5.8,
                bare_w=65.18,bare_h=46.2,bare_x=2.6,bare_y=4.3,res='640 x 480 / 2-lane DSI'),
}
VARIANTS={
 'a':dict(name='A / larger row spacing',sw=9.,sh=7.,spx=11.,spy=9.5,nw=11.,nh=9.,npx=13.,npy=11.,bank_gap=2.),
 'b':dict(name='B / larger science caps',sw=9.5,sh=7.5,spx=11.,spy=9.,nw=11.5,nh=9.,npx=13.,npy=10.7,bank_gap=1.5),
}
PANEL_TOP=7.
LOWER_SEAT=.8
SEPARATION=2.2
KEY_BOTTOM=154.
CAP_CLEARANCE=.6

def key_top(panel):return PANEL_TOP+panel['h']+panel['tol']+LOWER_SEAT+SEPARATION
def keys_for(variant='a',panel='reference'):
    c=VARIANTS[variant];p=PANELS[panel];top=key_top(p);keys=[]
    def add(i,label,cx,cy,w,h,bank):
        keys.append(dict(switch=f'SW{i}',diode=f'D{i}',matrix_row=(i-1)//7+1,matrix_column=(i-1)%7+1,
                         label=label,bank=bank,x=round(cx-w/2,5),y=round(cy-h/2,5),
                         cx=round(cx,5),cy=round(cy,5),width=w,height=h))
    for row in range(4):
        for col in range(6):
            i=row*6+col+1
            add(i,f'S{i:02}',W/2+(col-2.5)*c['spx'],top+c['sh']/2+row*c['spy'],c['sw'],c['sh'],'scientific')
    y=top+3*c['spy']+c['sh']+c['bank_gap']
    for col,label in enumerate(['L','U','OK','D','R']):add(25+col,label,W/2+(col-2)*10,y+4,8,8,'navigation')
    y+=8+c['bank_gap']
    labels=['7','8','9','/','DEL','4','5','6','*','(', '1','2','3','-',')','0','.','EXP','+','=']
    for row in range(4):
        for col in range(5):
            i=row*5+col
            add(30+i,labels[i],W/2+(col-2)*c['npx'],y+c['nh']/2+row*c['npy'],c['nw'],c['nh'],'numerical')
    return keys

class SVG:
    def __init__(self,w,h,title):
        self.width=w;self.height=h
        self.items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}mm" height="{h:g}mm" viewBox="0 0 {w:g} {h:g}">',
                    f'<title>{escape(title)}</title>',
                    '<metadata>Phase 4 preliminary engineering study. Units mm. No physical validation.</metadata>',
                    '<rect width="100%" height="100%" fill="white"/>']
    def rect(self,x,y,w,h,fill='none',stroke='#233b49',r=0,dash=False,id=None):
        self.items.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}" stroke="{stroke}" stroke-width=".2"'+
                          (' stroke-dasharray="1 .7"' if dash else '')+(f' id="{escape(id)}"' if id else '')+'/>')
    def line(self,x,y,X,Y,color='#4f626c',dash=False):
        self.items.append(f'<path d="M{x:g},{y:g} L{X:g},{Y:g}" fill="none" stroke="{color}" stroke-width=".17"'+(' stroke-dasharray="1 .7"' if dash else '')+'/>')
    def circle(self,x,y,r,color='#617684'):
        self.items.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="none" stroke="{color}" stroke-width=".15"/>')
    def text(self,x,y,t,size=2.5,anchor='start',color='#172e3b'):
        self.items.append(f'<text x="{x:g}" y="{y:g}" font-family="Arial, Helvetica, sans-serif" font-size="{size:g}" text-anchor="{anchor}" fill="{color}">{escape(str(t))}</text>')
    def lines(self,x,y,lines,size=2.5,step=5):
        for i,t in enumerate(lines):self.text(x,y+i*step,t,size)
    def dimh(self,x,X,y,t):
        self.line(x,y,X,y)
        for z in [x,X]:self.line(z,y-.8,z,y+.8)
        self.text((x+X)/2,y-1,t,2.2,'middle')
    def dimv(self,x,y,Y,t):
        self.line(x,y,x,Y)
        for z in [y,Y]:self.line(x-.8,z,x+.8,z)
        self.text(x+1,(y+Y)/2,t,2.2)
    def arrow(self,x,y,X,Y,color='#ad6123'):
        self.line(x,y,X,Y,color)
        a=math.atan2(Y-y,X-x)
        for b in [a+2.7,a-2.7]:self.line(X,Y,X+2*math.cos(b),Y+2*math.sin(b),color)
    def heading(self,title,subtitle):
        self.text(12,13,title,4.5);self.text(12,20,subtitle,2.6)
    def save(self,name):
        (OUT/name).write_text('\n'.join(self.items+['</svg>'])+'\n',encoding='utf8')

def draw_front(s,ox,oy,variant='a',panel='reference',markers=True):
    p=PANELS[panel];ks=keys_for(variant,panel);body_y=PANEL_TOP+p['tol']/2
    s.rect(ox,oy,W,H,'#f7f9fa',r=3,id='enclosure')
    s.rect(ox+.8,oy+.8,75.4,160.4,'none','#a1acb4',r=2.2,dash=True)
    s.rect(ox+27,oy,45,32,'none','#b57529',dash=True,id='camera-projection')
    s.text(ox+49.5,oy+4,'CAMERA BEHIND SCREEN',1.8,'middle')
    x=(W-p['w'])/2
    s.rect(ox+x,oy+body_y,p['w'],p['h'],'#edf1f4','#a6b4be',r=.5,id='assembly-envelope')
    s.rect(ox+x+p.get('bare_x',0),oy+body_y+p.get('bare_y',0),p.get('bare_w',p['w']),p.get('bare_h',p['h']),
           '#d8e2e8','#526d80',r=.5,id='panel-body')
    s.rect(ox+(W-p['glass_w'])/2,oy+body_y+(p['h']-p['glass_h'])/2,p['glass_w'],p['glass_h'],'none','#ae5b99',r=.5,id='touch-glass')
    s.rect(ox+x+p['ax'],oy+body_y+p['ay'],p['aw'],p['ah'],'#244f61','#244f61',id='active-area')
    s.text(ox+x+p['ax']+p['aw']/2,oy+body_y+p['ay']+p['ah']/2,'LANDSCAPE',3,'middle',color='white')
    s.text(ox+x+p['ax']+p['aw']/2,oy+body_y+p['ay']+p['ah']/2+5,p['res'],2.3,'middle',color='white')
    for k in ks:
        x=ox+k['x'];y=oy+k['y'];cx=ox+k['cx'];cy=oy+k['cy']
        s.rect(x,y,k['width'],k['height'],{'scientific':'#e3ebf0','navigation':'#e4eee6','numerical':'white'}[k['bank']],r=1,id=k['switch'])
        s.text(cx,cy+.8,k['label'],2.2,'middle')
        if markers:
            s.line(cx-.8,cy,cx+.8,cy,'#b84848');s.line(cx,cy-.8,cx,cy+.8,'#b84848')
    s.line(ox+.8,oy+KEY_BOTTOM,ox+76.2,oy+KEY_BOTTOM,'#b84848',True)
    s.rect(ox+33.5,oy+157,10,3,'#d8e0e4',r=.8)
    return ks

def front_sheet(variant='a',panel='reference',name=None):
    c=VARIANTS[variant];p=PANELS[panel];ks=keys_for(variant,panel)
    top=key_top(p);occupied=max(k['y']+k['height'] for k in ks)-top;spare=KEY_BOTTOM-top-occupied
    s=SVG(210,297,'pop!calc Phase 4 printable front / '+c['name'])
    s.heading('pop!calc / '+c['name'],'A4 / 1:1 / mm / print Actual size 100%; disable page scaling / PRELIMINARY')
    draw_front(s,24,35,variant,panel)
    s.dimh(24,101,30,'77 outside / R3')
    s.dimv(17,35,197,'162')
    s.dimv(104,35+top,189,f'{154-top:g} key region')
    science_w=5*c['spx']+c['sw'];number_w=4*c['npx']+c['nw']
    notes=[p['model'],f"Assembly {p['w']:g} x {p['h']:g}; depth {p['depth']:g}",
           f"Glass {p['glass_w']:g} x {p['glass_h']:g}",f"Active {p['aw']:g} x {p['ah']:g}; physical rotation",
           'Camera 45 x 32 REAR projection', 'Projection overlaps glass at a different Z',
           f"Science: 24 / caps {c['sw']:g} x {c['sh']:g}",f"Pitch {c['spx']:g} x {c['spy']:g}; occupied {science_w:g} wide",
           f"Side margins {(77-science_w)/2:g} each",'Navigation: 5 / caps 8 x 8 / X pitch 10',
           f"Bank edge gaps: {c['bank_gap']:g} / {c['bank_gap']:g}",f"Numbers: 20 / caps {c['nw']:g} x {c['nh']:g}",
           f"Pitch {c['npx']:g} x {c['npy']:g}; width {number_w:g}",f"Side margins {(77-number_w)/2:g} each",
           f"49 keys occupy {occupied:g} mm",f"Spare before end-cap: {spare:g} mm",'Red crosses mark exact key centres',
           'Caps R1; shell R3 (study values)', 'Caps rest flush/recessed, Z0.1 +/-0.1',
           '0.5mm key travel TARGET, unverified', 'Front apertures cap +0.6 total (study)',
           'S01-S24 function legends unassigned','No change to SW1-SW49 wiring',
           'A/B compare geometry; feel needs a jig']
    s.lines(119,35,notes,2.35,5.7)
    s.dimh(24+(77-science_w)/2,24+(77+science_w)/2,205,f'{science_w:g} science envelope')
    s.dimh(24+(77-number_w)/2,24+(77+number_w)/2,213,f'{number_w:g} numeric envelope')
    s.lines(17,225,[f"Vertical: 7 upper front reserve + {p['h']+p['tol']:g} max panel + 0.8 seat + 2.2 separation",
                    f"+ {154-top:g} entire key region + 8 end-cap = 162. Rear camera bay extends to Y32.",
                    'Print both variants on rigid card; try repeated numbers, navigation and shifted functions.',
                    'Record slips, adjacent hits, reach and fatigue. Flat paper cannot validate switch force/travel.',
                    'Use the 100mm ruler below; browser zoom alone does not preserve physical scale.'],2.5,5.5)
    s.dimh(17,117,265,'100 mm reference')
    s.text(17,282,'Coordinates: upper-left body (0,0), x right, y down. See Phase 4 CSV / engineering notes.',2.3)
    s.save(name or f'keypad-variant-{variant}-1to1.svg')

def stackup():
    s=SVG(297,210,'pop!calc local dimensioned depth sections')
    s.heading('pop!calc / local stack-up sections','A4 landscape / 1:1 mm / front Z0, rear Z14 / labelled allocations are not measured parts')
    zones=[(12,'A / display + processor / Y45'),(109,'B / keyboard + battery / Y100'),(206,'C / processor + cell boundary / X55')]
    for x,t in zones:s.text(x,32,t,2.6)
    for x,_ in zones[:2]:
        s.rect(x,40,77,14,'none');s.rect(x,53.2,77,.8,'#9caeb8')
        s.line(x,53,x+77,53,'#bf4f40',True);s.dimv(x+79,40,54,'14')
    # X-Z at Y45: floating screen over stationary main PCB and module.
    x=12;y=40
    s.rect(x+3.9,y+.35,69.2,3.95,'#b8d8e4')
    s.rect(x+4,y+4.3,69,.25,'#f5d4a2')
    s.rect(x+4,y+4.55,69,.5,'#9caeb8')
    s.rect(x+3,y+6.8,71,1.6,'#78aa92')
    s.rect(x+43,y+8.5,25,3.3,'#e7b98a',dash=True)
    s.rect(x+8,y+8.4,25,2.1,'#dec7a0')
    s.arrow(x+73,y+5.05,x+73,y+5.85)
    s.lines(x,65,['Panel3.95 nominal /4.25 max incl CTP','Adhesive0.25 +/-0.05; seat0.50 +/-0.05',
                  'Seat parking stroke0.80 +/-0.05 inward','Main PCB front Z6.8 +/-0.1;1.6 +/-0.1',
                  'Module3.30 nominal official image', 'Allocate3.60 max +0.15 solder max',
                  'Worst module rear Z12.35; rear inside13.05', '14mm:0.70 rear gap;13mm:-0.30 FAIL',
                  '2.1mm inductor in separate left region'],2.25,5)
    # X-Z at Y100: moving keypad PCB independently above stationary pack.
    x=109
    s.rect(x,y,77,.8,'#aab6bf')
    for cx in [12.5,25.5,38.5,51.5,64.5]:
        s.rect(x+cx-5.5,y+.1,11,1.1,'#dae2e6',r=.3)
        s.rect(x+cx-1,y+1.2,2,1.5,'#dae2e6')
        s.rect(x+cx-3,y+2.7,6,.3,'#f1cba1',r=.15)
    s.rect(x+5.5,y+3,66,1,'#78aa92')
    s.rect(x+5.5,y+4,66,.6,'#b2bcc5')
    s.rect(x+5.5,y+6,66,.15,'none','#b45b39',dash=True)
    s.rect(x+11,y+7.8,55,4.5,'#ebc987',dash=True)
    s.rect(x+11,y+12.3,55,.6,'#f6e6ca')
    s.rect(x+11,y+12.9,55,.3,'#aab6bf')
    s.arrow(x+72,y+4.6,x+72,y+6)
    s.lines(x,65,['Cap rest Z0.1 +/-0.1: no outside protrusion','Keytop travel0.5 TARGET; contact stroke TBD',
                  '6mm dome height0.30 (not stroke)', 'Key PCB1.0 +/-0.1; frame+insulation0.6',
                  'Keyunit park stroke1.4 +/-0.1', 'Worst parked underside Z6.35',
                  'Pack4.5 +/-0.2; swelling reserve0.6', 'Worst pack front insulation Z7.15',
                  '14mm:0.80 gap;13mm:-0.20 FAIL'],2.25,5)
    # Y-Z view: shows module and cell in non-overlapping longitudinal regions.
    x=206
    s.rect(x,40,25,14,'#e7b98a',dash=True);s.text(x+12.5,47,'module Y34-59',1.8,'middle')
    s.rect(x+45,40,22,14,'#ebc987',dash=True);s.text(x+56,47,'pack Y79-146',1.8,'middle')
    s.dimh(x+25,x+45,58,'20 separation in Y')
    s.lines(x,65,['Y gaps shown at1:1 along horizontal axis.', 'Depth boxes here are full allocation windows;',
                  'use sections A/B for actual Z layers.', 'Module nominal25 x25; height3.30',
                  'Protected pack target55 x67 x4.5', 'Pack drawing / wire exits / NTC absent',
                  'Module above cell in SAME XY would FAIL', 'Battery must not touch solder or tall parts',
                  'Camera swept bay endsY32; module startsY34'],2.25,5)
    s.lines(12,121,[
       'Worst cases include: body thickness -0.10, rear wall +0.05; PCB position +0.10 and thickness +0.10; module3.60 allocation.',
       'Display parked bottom worst Z6.35; main PCB minimum front6.70 =>0.35 clearance. Main PCB is fixed during seating.',
       'Keyunit park worst Z6.35 includes PCB/support/seat variations; battery front worst7.15 =>0.80 at14mm.',
       'H028A16 side FPC pocket is separate from processor; Tailor3.44 max depth would improve display-side Z clearance.',
       'Selected USB connector is not mechanically qualified: reserve10 x8 x3.5 body plus shell stakes / plug load path.',
       'Main PCB remains native1.6mm; study keypad PCB1.0mm requires future physical board partition, no electrical edit made.',
       'Flush/recessed keytops keep the outside depth target intact. A proud cap would need a correspondingly thinner sleeve.',
       'All insulation, swelling, cam and mount values are engineering assumptions unless a source is named. See internal-stackup.md.',
       'These local allocations do not establish assembled RF performance, component tolerances, dome feel or manufacturing readiness.'
    ],2.5,5.6)
    s.dimh(12,112,190,'100 mm reference')
    s.save('internal-stackup.svg')

def exploded():
    s=SVG(420,297,'pop!calc orthographic exploded cartridge study')
    s.heading('pop!calc / cartridge components and seating mechanism','A3 / dimensions mm / orthographic component views at1:1; exploded separations are illustrative')
    # Explicit front-plane component envelopes, not a perspective rendering.
    for x,t in [(15,'Continuous sleeve'),(115,'Floating front subassemblies'),(215,'Fixed electronics spine'),(315,'Two retention concepts')]:s.text(x,31,t,3)
    s.rect(15,38,77,162,'#f2f5f7',r=3)
    s.rect(18.4,45.4,70.2,49.,'white',r=.8)
    s.rect(19.5,97.5,68,94,'white',r=1)
    s.dimh(15,92,208,'77');s.dimv(9,38,200,'162')
    s.lines(15,221,['CNC prototype: bottom-open closed-back sleeve.', 'Screen opening and49 holes are machined.',
                     'Drawing shows key region as one opening only', 'for exploded clarity; front SVG has49 caps.',
                     'No front screws. Rear/side walls remain joined.'],2.4,5)
    # Separate display and keypack, not an impossible sliding entire stack.
    s.rect(115+3.9,45.1,69.2,50,'#c0dce5',r=.5)
    s.rect(115+5.5,98.5,66,91.5,'#dce8df',r=1)
    s.text(153.5,72,'display seat / Z stroke0.8',2.7,'middle')
    s.text(153.5,140,'key mat + domes + key PCB',2.6,'middle')
    s.text(153.5,146,'Z stroke1.4, independent of cell',2.6,'middle')
    for x in [116.2,188.3]:s.rect(x,93,2.5,99,'#e6c595')
    s.lines(115,221,['Two side cam bars:12mm Y travel.', 'Different ramp rises:0.8 display /1.4 keys.',
                      'Parallel-motion guide pins; spring-return plates.', 'Three hard Z pads determine final height.',
                      'Round pin + slot locate XY without overconstraint.'],2.4,5)
    s.rect(215+2,38,73,154,'none','#5e737e',r=1)
    s.rect(218,71,71,27,'#8ab19d');s.rect(258,72,25,25,'#e1bb8b')
    s.rect(226,117,55,67,'#ead29d',dash=True)
    s.rect(242,38,45,32,'#e8cfb0',dash=True)
    s.rect(219,38,19,14,'none','#6b73a3',dash=True)
    s.text(253.5,153,'stationary protected pack',2.5,'middle')
    s.rect(215,194,77,6,'#c3cdd1',r=1)
    s.lines(215,221,['Main board Y33-60, native1.6mm.', '25x25 module separate from cell.',
                      '55x67 pack target, unselected.', 'Camera rear bay45x32; dynamic flex separate.',
                      'USB/end-cap stops transfer plug forces.'],2.4,5)
    # Cam profile in Y-Z, exact run/rise, offset for readability.
    x=315;y=60
    s.line(x,y,x+12,y-1.4);s.line(x+12,y-1.4,x+20,y-1.4)
    s.dimh(x,x+12,y+7,'12 cam run');s.dimv(x+23,y-1.4,y,'1.4 rise')
    s.text(x,y-12,'M1: twin captive cam bars / preferred',2.8)
    s.lines(x,85,['Assembly inward/parked; insert from bottom.', 'Draw bars12mm after axial datum engages.',
                     'End-cap screws lock bars against hard stops.', 'Cam load is seals/return springs, NOT49 domes.',
                     '12N total assumed; mu0.2; input ~3.9N', '(key ramp atan(1.4/12), friction estimate).'],2.4,5.5)
    s.text(x,134,'M2: rear-access jacks + fixed keymat',2.8)
    s.lines(x,143,['Preload captive keymat into sleeve from bottom.', 'Insert fixed spine behind it with positive gap.',
                     'Small jack screws act through service end.', 'Separate screen retainer seats on three pads.',
                     'Fewer sliding ramps, more awkward tool access.', 'Requires return springs / captive jack heads.',
                     'No part passes through solid front material.'],2.4,5.5)
    s.lines(315,221,['M1 needs precision ramps and service interlock.', 'M2 needs stronger internal bosses/tool channels.',
                       'Extruded tube needs machined holes and top', 'closure; CNC pocketed sleeve is easier first.',
                       'Material strength and drop/torsion remain open.'],2.4,5)
    s.dimh(15,115,275,'100 mm reference')
    s.save('unibody-cartridge-exploded.svg')

def assembly():
    s=SVG(420,297,'pop!calc four-step assembly and reverse service sequence')
    s.heading('pop!calc / assembly and service sequence','A3 / 1:1 front projection / seated Y origin at device top / inward Z motion described below')
    titles=['1. Park and lock','2. Insert along guides','3. Locate against stops','4. Seat and retain']
    shifts=[48,24,0,0]
    for i,(title,dy) in enumerate(zip(titles,shifts)):
        x=14+102*i;y=35
        s.text(x,y-7,title,3)
        s.rect(x,y,77,162,'none',r=3)
        s.rect(x+2,y+1+dy,73,153,'none','#bc783a',r=1,dash=True)
        s.rect(x+5.5,y+60.5+dy,66,91.5,'none','#719789',dash=True)
        s.rect(x+3.9,y+7.1+dy,69.2,50,'none','#719789',dash=True)
        if i<2:s.arrow(x+38.5,y+180,x+38.5,y+165)
        if i==3:
            s.rect(x,y+156,77,6,'#d4dce1',r=.8)
            s.circle(x+7,y+159,.8);s.circle(x+70,y+159,.8)
            s.arrow(x+5,y+153,x+5,y+141);s.arrow(x+72,y+153,x+72,y+141)
        notes=[
          ['Camera retracted and transport-locked.', 'Keyunit parked1.4 inward; display0.8.', 'Cap faces below inner wall before sliding.'],
          ['Camera, pack and main PCB fixed on spine.', 'Round/slot guides stop yaw and roll.', 'No gasket or keycap rubs the front.'],
          ['Engage axial shoulder / round+slot pins.', 'Verify camera top opening alignment.', 'All apertures align before normal seating.'],
          ['Move cam bars12; hard pads set Z.', 'Fasten bottom cap to spine/sleeve bosses.', 'Release camera lock only after seating.']
        ][i]
        s.lines(x,244,notes,2.35,5.5)
    s.text(14,270,'Service: isolate power / disconnect pack via cap access; lock camera; release bar retention; retract plates fully; then withdraw spine.',2.7)
    s.text(14,277,'Interlock must prevent axial extraction with cams seated. Prove swept clearances with a transparent full-length sleeve jig.',2.7)
    s.save('assembly-sequence.svg')

def camera():
    s=SVG(297,210,'pop!calc camera swept-envelope study')
    s.heading('pop!calc / retractable camera clearance','A4 landscape / 1:1 mm / rear-facing lens / provisional head dimensions, no camera circuit release')
    x=16;y=43
    s.rect(x,y,77,82,'#f7f9fa',r=3)
    s.rect(x+27,y,45,32,'none','#ae6931',dash=True)
    s.rect(x+29,y+1,41,28,'none','#ae6931')
    s.rect(x+32,y+3,35,16,'#e8c8a3',dash=True)
    s.circle(x+49.5,y+11,3)
    s.rect(x+29,y-15,41,28,'none','#ae6931',dash=True)
    s.circle(x+49.5,y-5,3)
    s.arrow(x+74,y+11,x+74,y-5)
    s.dimv(x+80,y-15,y+1,'16 stroke')
    s.dimh(x+27,x+72,y+35,'45 guide / sweep bay')
    s.rect(x+43,y+34,25,25,'#e6c79c',dash=True)
    s.text(x+55.5,y+48,'P4 module',2.2,'middle')
    s.rect(x+4,y+16,19,14,'none','#6a98b1',dash=True)
    s.text(x+13.5,y+23,'display FPC',1.8,'middle')
    s.rect(x+3,y+1,20,13,'none','#8a86ad',dash=True)
    s.text(x+13,y+8,'RF trial bay',1.8,'middle')
    s.rect(x+30,y+22,10,10,'none','#6a98b1',dash=True)
    s.text(x+35,y+29,'loop',1.8,'middle')
    s.text(117,34,'Camera candidate evidence / dimensions',3.2)
    s.lines(117,43,[
      'Waveshare RPi FPC Camera (B), SKU20869:',
      'catalogue overall35 x16; OV5647, two-lane CSI.',
      'Depth and rigid-head outline NOT verified.',
      'Allocate head <=35 x16 x5.0 inside41 x28 sled.',
      '45 x32 x6.0 bay at X27 Y0 Z6.8.',
      'No board/component may enter this sweep.',
      'Lens centre Y11 retracted ->Y-5 deployed;',
      'assumed lens radius3 gives2mm top clearance.',
      'Guide engagement deployed:13mm nominal.',
      'Two side guides + end stop + retract lock.',
      'Spring study k0.08N/mm, preload0.5N:',
      '0.5-1.78N plus friction / latch, target <3N.',
      'Energy18.24mJ: damp stop, no glass impact.',
      'Manual push latch first; motor adds volume.',
      'Flex R2.5 target; length >=55 target;',
      'supplier dynamic-rated cable required.',
      'Existing35mm FPC is not a proven moving loop.',
      'Sensing uses existing CAM_POSITION_N reserve.',
      'Retracted power-off needs all rails + I/O isolation.',
      'Do not equate U5 precursor cut with full isolation.'
    ],2.4,5.5)
    s.lines(16,139,['Front glass overlaps bay in XY, but is at Z0.35-4.60; parked display assembly ends <=Z6.35.',
                    'Camera bay beginsZ6.8:0.45 clearance to that maximum; actual lens/guide depth must be measured.',
                    'Rear inner wall worst13.05; bay ends12.8 =>0.25. At13 thick this bay fails by0.75.',
                    'Main PCB startsY33, moduleY34; camera bay endsY32. Battery beginsY79.',
                    'RF bay is only an experiment reservation; display/camera metal may detune it. No RF fit approval.',
                    'Wiper/labyrinth at slot, replaceable dust shutter and lens protector need detail design; not watertight.'],2.5,5.5)
    s.dimh(16,116,190,'100 mm reference')
    s.save('camera-clearance.svg')

def rear_projection():
    s=SVG(210,297,'pop!calc internal plan and component reservations')
    s.heading('pop!calc / internal XY reservations','A4 / 1:1 / front-view coordinates through shell; Z windows listed at right / no PCB placement')
    x=22;y=37;s.rect(x,y,77,162,'none',r=3)
    boxes=[('Camera sweep',27,0,45,32,'#f0d9b9','Z6.8-12.8'),('RF trial',3,1,20,13,'#e5e0f0','Z8-12'),
           ('Display FPC',4,16,19,14,'#cee3eb','Z5.6-9.5'),('Main PCB',3,33,71,27,'#d2e7da','Z6.8-8.4'),
           ('Module',43,34,25,25,'#e8c99b','Z8.5-11.8 nominal'),('Power pocket',8,34,25,24,'#efe0be','Z8.4-10.5'),
           ('Protected pack',11,79,55,67,'#e8c99b','Z7.8-12.3 nominal'),('USB cap',33.5,154,10,8,'#d7e1e6','part unselected')]
    for name,bx,by,bw,bh,color,z in boxes:
        s.rect(x+bx,y+by,bw,bh,color,dash=True);s.text(x+bx+bw/2,y+by+bh/2,name,2,'middle')
    s.rect(x+5.5,y+60.5,66,91.5,'none','#51896b',dash=True)
    s.text(x+38.5,y+70,'key PCB above battery / independent Z',2.2,'middle')
    s.lines(116,40,[f'{name}: {bw:g} x{bh:g}, {z}' for name,bx,by,bw,bh,color,z in boxes],2.2,7)
    s.lines(116,107,['Mainboard underside faces rear.', 'Contact keypad PCB faces front.',
                      'Perimeter spine routes wires / key FFC.', 'Power pocket is a bounding allocation,',
                      'not a finished buck-boost/charger layout.', 'No tall parts on battery projection.',
                      'Side rails at rear depth; no assumption', 'that glass must pass between rear rails.',
                      'Module nominal25x25, actual lands TBD.', 'Battery capacity/NTC/wires unqualified.',
                      'Keep solder and metal edges off cell.', 'Camera flex stays out of module zone.'],2.3,5.5)
    s.lines(16,220,['These plan windows allow intentional XY projection overlap only where Z intervals are separated.',
                    'Envelope collision audit covers modeled windows and moving seats, not detailed components or thermal/RF keepouts.',
                    'Antenna-specific keepout remains absent; its radio performance cannot be certified by a volume check.'],2.5,6)
    s.dimh(16,116,260,'100 mm reference');s.save('internal-plan-1to1.svg')

def write_dxf(name,variant='a',panel='reference'):
    e=[]
    def pair(c,v):e.extend([str(c),str(v)])
    def entity(kind,layer):pair(0,kind);pair(8,layer)
    def line(x,y,X,Y,layer):
        entity('LINE',layer)
        for c,v in [(10,x),(20,-y),(30,0),(11,X),(21,-Y),(31,0)]:pair(c,v)
    def arc(cx,cy,r,a,b,layer):
        entity('ARC',layer)
        for c,v in [(10,cx),(20,-cy),(30,0),(40,r),(50,a),(51,b)]:pair(c,v)
    def rect(x,y,w,h,r,layer):
        line(x+r,y,x+w-r,y,layer);line(x+w,y+r,x+w,y+h-r,layer)
        line(x+w-r,y+h,x+r,y+h,layer);line(x,y+h-r,x,y+r,layer)
        if r:
            for cx,cy,a,b in [(x+r,y+r,90,180),(x+w-r,y+r,0,90),(x+w-r,y+h-r,270,360),(x+r,y+h-r,180,270)]:arc(cx,cy,r,a,b,layer)
    pair(0,'SECTION');pair(2,'HEADER');pair(9,'$ACADVER');pair(1,'AC1015');pair(9,'$INSUNITS');pair(70,4);pair(0,'ENDSEC')
    pair(0,'SECTION');pair(2,'ENTITIES');rect(0,0,77,162,3,'OUTSIDE')
    p=PANELS[panel];rect((77-p['w'])/2,PANEL_TOP+p['tol']/2,p['w'],p['h'],.5,'DISPLAY')
    for k in keys_for(variant,panel):
        rect(k['x'],k['y'],k['width'],k['height'],1,'KEYCAPS')
        line(k['cx']-.8,k['cy'],k['cx']+.8,k['cy'],'CENTRES');line(k['cx'],k['cy']-.8,k['cx'],k['cy']+.8,'CENTRES')
    pair(0,'ENDSEC');pair(0,'EOF');(OUT/name).write_text('\n'.join(e)+'\n',encoding='ascii')

def bbox(name,x,y,z,w,h,d):return dict(name=name,x=x,y=y,z=z,w=w,h=h,d=d)
def intersects(a,b):return all(a[k]<b[k]+b[n]-1e-8 and b[k]<a[k]+a[n]-1e-8 for k,n in [('x','w'),('y','h'),('z','d')])

def calculations():
    layouts=[]
    for pn,p in PANELS.items():
        for vn,c in VARIANTS.items():
            ks=keys_for(vn,pn);bottom=max(k['y']+k['height'] for k in ks)
            layouts.append(dict(panel=pn,variant=vn,keys=49,key_top=key_top(p),available=round(KEY_BOTTOM-key_top(p),4),
                occupied=round(bottom-key_top(p),4),bottom=round(bottom,4),spare=round(KEY_BOTTOM-bottom,4),fits=bottom<=KEY_BOTTOM))
    # Worst-case components/swept unions, not just nominal seated bodies.
    # Individual pieces within each subassembly are intentionally not separate collision candidates.
    bodies=[bbox('display full parked sweep',3.8,7,0.3,69.4,50.2,6.05),
            bbox('camera bay / all deployment states inside body',27,0,6.8,45,32,6),
            bbox('main PCB tolerance envelope',3,33,6.7,71,27,1.9),
            bbox('module maximum incl mounting',42.9,33.9,8.6,25.2,25.2,3.75),
            bbox('power components allocation',8,34,8.6,25,24,2.3),
            bbox('key unit swept envelope',5.5,60.5,0,66,91.5,6.35),
            bbox('pack with insulation/swelling envelope',10.8,78.8,7.15,55.4,67.4,5.9),
            bbox('display folded flex/connector pocket',4,16,5.6,19,14,3.9),
            bbox('USB allocation',33.5,154,5,10,8,3.5)]
    # Flex rear pocket is an intended physical continuation of the display, not an independent conflicting body.
    allowed={frozenset(['display full parked sweep','display folded flex/connector pocket'])}
    collisions=[]
    for a,b in itertools.combinations(bodies,2):
        if intersects(a,b) and frozenset([a['name'],b['name']]) not in allowed:collisions.append([a['name'],b['name']])
    tolerance={
      'sleeve_width_min':76.9-2*.85,
      'guide_gap_min':76.9-2*.85-2*.85,
      'spine_width_max':73.1,
      'slide_total_clearance_min':round(76.9-2*.85-2*.85-73.1,5),
      'glass_pocket_clearance_min':73.3-72.85,
      'cap_to_aperture_per_side_min':(.6-.1-.05)/2-(.05+.05+.05),
      'key_park_front_clearance_min':0+1.3-.85-.05,
      'display_park_front_clearance_min':.3+.75-.85-.05,
      'display_park_to_main_pcb_min':6.7-6.35,
      'key_park_to_pack_at14_min':7.15-6.35,
      'key_park_to_pack_at13_min':6.15-6.35,
      'module_rear_clearance14_min':13.05-12.35,
      'module_rear_clearance13_min':12.05-12.35,
      'camera_rear_clearance14_min':13.05-12.8,
      'camera_rear_clearance13_min':12.05-12.8,
    }
    # Explicit geometric comparison of generic key apertures at worst nominal positions.
    keytol=[]
    for vn,c in VARIANTS.items():
        gaps=[c['spx']-c['sw'],c['spy']-c['sh'],c['npx']-c['nw'],c['npy']-c['nh'],2.]
        keytol.append(dict(variant=vn,min_nominal_cap_gap=min(gaps),min_nominal_metal_web=min(gaps)-.6,
                           min_web_assumed_worst=min(gaps)-.6-.2))
    result=dict(units='mm',outside=[77,162,[13,14]],panel_top=PANEL_TOP,lower_seat=LOWER_SEAT,separation=SEPARATION,
                key_bottom=KEY_BOTTOM,panels=PANELS,variants=VARIANTS,layouts=layouts,
                tolerance=tolerance,key_apertures=keytol,bodies=bodies,unexpected_envelope_collisions=collisions,
                intended_projection_overlaps=['display/module/camera in distinct Z regions','keypad/battery in distinct Z regions'],
                status='PRELIMINARY; no physical, tactile, structural or RF validation')
    return result

def generate():
    OUT.mkdir(exist_ok=True)
    front_sheet('a','reference','front-panel-1to1.svg')
    for vn in VARIANTS:front_sheet(vn);write_dxf(f'keypad-variant-{vn}-1to1.dxf',vn)
    front_sheet('b','highres','display-highres-fit-1to1.svg')
    stackup();exploded();assembly();camera();rear_projection()
    for vn in VARIANTS:
        ks=keys_for(vn)
        with (OUT/f'keypad-variant-{vn}-coordinates.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(ks[0]));w.writeheader();w.writerows(ks)
    data=calculations();(OUT/'phase4-study.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'layouts':data['layouts'],'tolerance':data['tolerance'],'unexpected_collisions':data['unexpected_envelope_collisions']},indent=2))

if __name__=='__main__':
    raise SystemExit('Superseded by Phase 4 display reset: minimum 3.5 inch. Compact study is archived; do not regenerate active drawings.')
