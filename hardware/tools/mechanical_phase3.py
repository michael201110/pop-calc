"""Reproducible 1:1 mechanical studies. Dimensions are mm; not production CAD.

Run from any directory with Python 3. No KiCad files are written.
"""
from pathlib import Path
import csv
import json
from html import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'mechanical'
OUT.mkdir(exist_ok=True)
W, H = 77.0, 162.0
KEY_TOP, KEY_BOTTOM = 66.2, 154.0
CANDIDATES = [
    ('A V3-1', 92.5, 56., 5.1, .2),
    ('A V3-2', 93., 55., 5.6, .2),
    ('B Focus', 82.94, 54.46, 5.5, .3),
    ('C ST7365P', 83., 54.5, 4.39, .2),
    ('D H028A16', 69.2, 50., 3.95, .2),
    # Screening only: manufacturer catalogue, no controlled drawing obtained.
    ('E H28VG072A screening', 74., 58.9, 3.5, None),
]
CONFIGS = [
    dict(name='A - spaced navigation row', science_pitch=9., number_pitch=10.5, nav='row'),
    dict(name='B - tighter vertical spacing', science_pitch=8., number_pitch=10., nav='row'),
    dict(name='C - cross navigation', science_pitch=9., number_pitch=10.5, nav='cross'),
]

def keys_for(c):
    keys = []
    def key(sw, label, x, y, w, h, group):
        keys.append(dict(switch=f'SW{sw}', diode=f'D{sw}',
                         matrix_row=(sw-1)//7+1, matrix_column=(sw-1)%7+1,
                         label=label, x=x, y=y, width=w, height=h, group=group))
    y = KEY_TOP
    for row in range(4):
        for col in range(6):
            n = row*6+col+1
            key(n, f'S{n:02}', 6.5+11*col, y+row*c['science_pitch'], 9, 7, 'scientific')
    y += 3*c['science_pitch']+7+2
    if c['nav'] == 'row':
        for i, label in enumerate(['L', 'U', 'OK', 'D', 'R']):
            key(25+i, label, 14.5+10*i, y, 8, 8, 'navigation')
        y += 8+2
    else:
        for i, (label, dx, dy) in enumerate([('L',0,8), ('U',8,0), ('OK',8,8), ('D',8,16), ('R',16,8)]):
            key(25+i, label, 27+dx, y+dy, 7, 7, 'navigation')
        y += 23+2
    labels = ['7','8','9','/','DEL','4','5','6','*','(', '1','2','3','- ',')','0','.','EXP','+','=']
    for row in range(4):
        for col in range(5):
            n = row*5+col
            key(30+n, labels[n], 7+13*col, y+row*c['number_pitch'], 11, 9, 'numerical')
    return keys

def overlap(a,b):
    return (a['x'] < b['x']+b['width']-1e-8 and b['x'] < a['x']+a['width']-1e-8
            and a['y'] < b['y']+b['height']-1e-8 and b['y'] < a['y']+a['height']-1e-8)

class SVG:
    def __init__(self,w,h,title):
        self.items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
                    f'<title>{escape(title)}</title>', '<rect width="100%" height="100%" fill="white"/>',
                    '<style>text{font-family:Arial,sans-serif;fill:#182b36} .dim{stroke:#4d5964;stroke-width:.15;fill:none} .dash{stroke-dasharray:1.2 .8}</style>']
    def rect(self,x,y,w,h,fill='none',stroke='#253e4d',r=0,dash=False):
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width=".22"'+(' class="dash"' if dash else '')+'/>')
    def line(self,x,y,X,Y,color='#4d5964',dash=False):
        self.items.append(f'<path d="M{x},{y} L{X},{Y}" fill="none" stroke="{color}" stroke-width=".18"'+(' class="dash"' if dash else '')+'/>')
    def text(self,x,y,t,size=2.4,anchor='start',color='#182b36'):
        self.items.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" style="fill:{color}">{escape(str(t))}</text>')
    def dimh(self,x,X,y,label):
        self.line(x,y,X,y)
        for z in [x,X]:self.line(z,y-1,z,y+1)
        self.text((x+X)/2,y-1,label,2.3,'middle')
    def dimv(self,x,y,Y,label):
        self.line(x,y,x,Y)
        for z in [y,Y]:self.line(x-1,z,x+1,z)
        self.text(x+1.5,(y+Y)/2,label,2.3)
    def save(self,name):
        (OUT/name).write_text('\n'.join(self.items+['</svg>'])+'\n',encoding='utf8')

def front(s,ox,oy,c,detail=False):
    s.rect(ox,oy,W,H,'#f5f7f8',r=3)
    # Rails and placement envelopes are study assumptions, not machined features.
    s.rect(ox+1.8,oy+1,73.4,160,'none','#a0aab0',dash=True)
    s.rect(ox+26,oy,25,10,'#f5e3cc','#a26a21',dash=True)
    s.text(ox+38.5,oy+6,'CAM reserve',2.1,'middle')
    s.rect(ox+2.15,oy+10,71.7,52.2,'none','#9c5d14',dash=True)
    s.rect(ox+3.9,oy+11.1,69.2,50,'#d7dfe4','#566b78')
    s.rect(ox+3.95,oy+11.15,69.1,49.9,'none','#a061a7')
    # CW physical rotation: AA offset is 8.6mm horizontally and 3.4mm vertically.
    s.rect(ox+12.5,oy+14.5,57.6,43.2,'#244e60','#1c556a')
    s.text(ox+41.3,oy+32,'LANDSCAPE',3,'middle',color='white')
    s.text(ox+41.3,oy+37,'320 x 240 / IPS + touch',2.3,'middle',color='white')
    s.rect(ox+2.15,oy+22,1.65,25,'#f5d7a8','#a26a21',dash=True)
    s.line(ox+3.9,oy+35,ox+14,oy+35,'#edb56a',True)
    s.rect(ox+4.8,oy+22,16,25,'none','#edb56a',dash=True)
    s.text(ox+38.5,oy+64.5,'3mm screen/key separation + seating',1.9,'middle')
    for k in keys_for(c):
        color={'scientific':'#e1e8ee','navigation':'#e0ebe5','numerical':'#fff'}[k['group']]
        s.rect(ox+k['x'],oy+k['y'],k['width'],k['height'],color,r=1)
        s.text(ox+k['x']+k['width']/2,oy+k['y']+k['height']/2+.8,k['label'],2.3,'middle')
    s.line(ox+1,oy+154,ox+76,oy+154,'#af3d32',True)
    s.rect(ox+33.5,oy+157,10,3,'#ddd',r=.8)
    s.text(ox+38.5,oy+156.3,'USB-C reserve',1.8,'middle')
    if detail:
        s.dimh(ox,ox+77,oy-5,'77 outside')
        s.dimv(ox-8,oy,oy+162,'162')
        s.dimv(ox+80,oy+11.1,oy+61.1,'50 LCD')
        s.dimv(ox+80,oy+KEY_TOP,oy+154,'87.8 keys')
        s.dimh(ox+6.5,ox+70.5,oy+169,'64 science occupied')
        s.dimh(ox+7,ox+70,oy+176,'63 numerical occupied')

def generate():
    report={'units':'mm','status':'PRELIMINARY - sample and ergonomic verification required',
            'outside':[77,162,13,14], 'wall_assumed':.8,'rail_assumed':1.,
            'flat_cartridge_width':73.4,'key_region':[KEY_TOP,KEY_BOTTOM],
            'margin_budget':{'camera':10,'seating_total':2,'screen_key_separation':3,'bottom_cap_USB':8,'misc_tolerance':1},
            'candidates':[], 'layouts':[]}
    for name,w,h,d,t in CANDIDATES:
        worst_h=h+(t or 0)
        report['candidates'].append(dict(name=name,landscape_width=w,landscape_height=h,depth=d,
            outline_plus_tolerance_height=worst_h if t is not None else None,outline_tolerance=t,
            keypad_height_nominal=round(162-h-24,3),keypad_height_tolerance=round(162-worst_h-24,3) if t is not None else None,
            width_excess_nominal=round(w-73.4,3),body_width_fits=w+(t or 0)<=73.4,
            note='Screening dimensions only' if t is None else 'Manufacturer drawing; FPC extra'))
    for c in CONFIGS:
        keys=keys_for(c)
        assert len(keys)==49 and len({k['switch'] for k in keys})==49
        assert {k['switch'] for k in keys}=={f'SW{i}' for i in range(1,50)}
        assert all(not overlap(a,b) for i,a in enumerate(keys) for b in keys[i+1:])
        assert all(k['x']>=1.8 and k['x']+k['width']<=75.2 for k in keys)
        bottom=max(k['y']+k['height'] for k in keys)
        report['layouts'].append(dict(**c,keys=49,occupied_height=round(bottom-KEY_TOP,3),
                                      bottom=round(bottom,3),clearance=round(KEY_BOTTOM-bottom,3),
                                      fits=bottom<=KEY_BOTTOM))
    assert report['layouts'][0]['fits'] and not report['layouts'][2]['fits']
    (OUT/'study.json').write_text(json.dumps(report,indent=2)+'\n')
    with (OUT/'key-coordinates.csv').open('w',newline='',encoding='utf8') as f:
        ks=keys_for(CONFIGS[0]);writer=csv.DictWriter(f,fieldnames=list(ks[0]));writer.writeheader();writer.writerows(ks)
    with (OUT/'display-budgets.csv').open('w',newline='',encoding='utf8') as f:
        rows=report['candidates'];writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    s=SVG(210,297,'pop!calc Phase 3 front study / 1:1 / mm')
    s.text(15,14,'pop!calc / LANDSCAPE front study',5)
    s.text(15,21,'A4 / 1:1 / print at 100%, disable Fit to page / PRELIMINARY',2.8)
    front(s,28,37,CONFIGS[0],True)
    notes=['BODY R3 / keycap R1 assumptions','D: HOTHMI TFT-H028A16QVIST4C10',
           'LCD outline: 69.2 x 50.0 (+/-0.2)', 'CTP glass: 69.1 x 49.9 (+/-0.2)',
           'Active: 57.6 x 43.2; CW rotation', 'Nominal LCD at x3.9 y11.1',
           'Orange: installation / FPC reserves', 'Purple: touch glass; grey: LCD body',
           '69.4 maximum body + 1.65 fold', '+ 0.65 seating = 71.7 installed width',
           'Side bend R1 assumed, NOT approved', '16 x 25 rear connector pad reserve',
           'Flex unfolded extends sideways:', '39 TFT / 50.95 CTP, must fold rear',
           '6 columns x 4 science rows = 24', '5 navigation controls in one row',
           '5 columns x 4 number rows = 20', '49 total; see key-coordinates.csv',
           'Science: 9 x 7 caps / 11 x 9 pitch', 'Numbers: 11 x 9 / 13 x 10.5 pitch',
           'Navigation: 8 x 8 / 10 pitch', 'Bank gaps 2 / 2; spare below 1.3',
           'Science side margins 6.5 / 6.5', 'Number side margins 7 / 7',
           'Camera 25 x 10 reserve, unselected', 'USB 10 x 3 reserve, unselected',
           'S01-S24 functions NOT assigned', 'No PCB placement or routing implied']
    for i,t in enumerate(notes):s.text(126,38+i*5.2,t,2.45)
    s.text(20,219,'Vertical chain: 10 camera + 1 seat + 50.2 max LCD + 1 seat + 1 tolerance',2.7)
    s.text(20,225,'+ 3 separation + 87.8 key region + 8 end-cap = 162 mm',2.7)
    s.text(20,235,'49 keys occupy 86.5 mm. Cap sizes are mock-up targets; comfort is unproven.',2.7)
    s.text(20,241,'Recessed glass is behind sleeve aperture; cam seats plate after axial insertion.',2.7)
    s.text(20,247,'Do not use this study as a machining, flex-forming or PCB manufacturing drawing.',2.7)
    s.dimh(20,120,262,'100 mm scale check')
    s.text(20,277,'Coordinates measured from device upper-left. Source drawing: hothmi-h028a16.pdf V2-1.',2.4)
    s.save('front-panel-1to1.svg')
    s=SVG(420,297,'pop!calc three full-size keyboard configurations')
    s.text(15,14,'pop!calc / three 49-key configurations / A3 1:1',5)
    s.text(15,21,'Same 77 x 162 shell and selected 2.8-inch panel; identical science / number keycap sizes.',3)
    for i,c in enumerate(CONFIGS):
        ox=25+i*132
        s.text(ox,31,c['name'],3)
        front(s,ox,39,c)
        r=report['layouts'][i]
        for j,t in enumerate([f"Science pitch 11 x {c['science_pitch']:g}; numbers 13 x {c['number_pitch']:g}",
                              f"Keys occupy {r['occupied_height']:g}; available 87.8",
                              f"Spare {r['clearance']:g} mm / {'FITS' if r['fits'] else 'FAILS height'}",
                              ['Preferred spacing; navigation is a row.', 'Closer caps; more separation reserve.', 'Cross cluster extends into end-cap.'][i]]):
            s.text(ox,213+6*j,t,2.6)
    s.text(25,252,'A is the most spacious fitting study. C preserves cap sizes and shows the conflict without shrinking or removing keys.',3)
    s.text(25,259,'Geometry is checked by mechanical_phase3.py. Print and handle a physical mock-up before claiming comfortable operation.',3)
    s.dimh(25,125,275,'100 mm scale check')
    s.save('layout-comparison-1to1.svg')
    # Local sections in separate XY regions: all values beyond panel maximum are allocations.
    s=SVG(297,210,'pop!calc local depth sections / 1:1 / provisional')
    s.text(15,13,'pop!calc / local cross-sections / A4 landscape / 1:1',5)
    s.text(15,20,'Front z=0, back z=14. Dimensions in mm; section widths are selected XY windows, not the whole device.',2.8)
    zones=[('Display + module / y25-50',4.25,.3,1.,4.,'4.0 module HEIGHT LIMIT'),
           ('Keys + battery / y75-145',3.5,.5,1.,4.5,'4.5 protected PACK LIMIT'),
           ('Camera / y0-10',0.,0.,0.,10.4,'10.4 mechanism DEPTH LIMIT')]
    for i,(label,front_h,gap,pcb,back_h,back_label) in enumerate(zones):
        x=20+i*94;y=40
        s.text(x,y-9,label,2.7)
        s.rect(x,y,60,14,'none')
        s.rect(x,y,60,.8,'#b6bdc2') if i else None
        s.rect(x,y+13.2,60,.8,'#b6bdc2')
        if i<2:
            start=0. if i==0 else .8
            s.rect(x+3,y+start,54,front_h,'#b5d1db')
            pcb_z=start+front_h+gap
            s.rect(x+3,y+pcb_z,54,pcb,'#7fb195')
            s.rect(x+18,y+pcb_z+pcb,25,back_h,'#f3d5a4',dash=True)
            s.text(x,y+22,f'Front {front_h:g} + gap {gap:g} + PCB {pcb:g}',2.4)
            s.text(x,y+28,back_label,2.4)
            if i==0:
                s.text(x,y+34,'0.8 rear gap + 0.8 wall = 11.15',2.4)
                s.text(x,y+40,'13 / 14: spare 1.85 / 2.85',2.4)
                s.text(x,y+46,'Rear FPC zone replaces module locally',2.4)
            else:
                s.text(x,y+34,'+ 0.7 swelling + 0.5 pad + 0.8 wall',2.4)
                s.text(x,y+40,'Total 12.3; spare 0.7 / 1.7',2.4)
                s.text(x,y+46,'3.5 includes 1.0 travel; NOT a part',2.4)
        else:
            s.rect(x+10,y+1.8,40,10.4,'#f3d5a4',dash=True)
            s.text(x,y+22,back_label,2.4)
            s.text(x,y+28,'14 - 2(0.8 wall) - 2(1.0 gap)',2.4)
            s.text(x,y+34,'At 13 thick: limit is 9.4',2.4)
            s.text(x,y+40,'No selected camera / motor / guide',2.4)
            s.text(x,y+46,'No PCB or battery in moving sweep',2.4)
        s.dimv(x+62,y,y+14,'14')
        s.line(x,y+13,x+60,y+13,'#b63b30',True)
    notes=[
        'Dashed orange bodies are procurement LIMITS, not measured components. Red line shows 13mm rear outside plane.',
        'Display 4.25 = 3.95 +0.30 maximum, including touch glass. No second full cover glass is added.',
        'Module region at z5.55; module plus rear clearance must be <=6.65 at 13mm, <=7.65 at 14mm.',
        'The 4.0 module target has not been verified. Real PCB remains 1.6mm; add 0.6 to totals if retained.',
        'Key stack 3.5 includes rest cap, dome and travel envelope; stroke moves into the allowance, not added twice.',
        'Battery region excludes tall parts underneath. 2.1mm power inductor needs a separate lateral pocket.',
        'Flex/contact tail is 0.30 +/-0.05 at stiffener, not the bare-flex bending thickness. R1 is an unverified study.',
        'Fold + connector reserve: 3.3mm rear pocket, separated in XY from module; latch/tool access remains to prove.',
        'USB local zone y154-162: 3.5mm connector depth allocation + 1 PCB + 1 support + 1 clearance + 1.6 walls = 8.1.',
        'USB shell width, stake keepouts and plug entry must be checked against selected part; solid end-cap takes mating load.',
        'A simple axial slide catches keys. Insert plates lowered ~1.5mm, then end-cap cams seat display and keypad.',
        'The 1.5mm insertion motion shares spare Z; battery zone at 13mm has only 0.7 spare: needs a carrier recess or thinner key stack.',
        'Camera 25 x10 XY / 9.4-10.4 Z is a reserve, NOT evidence a retractable imaging mechanism fits.',
        'Aluminium needs a qualified RF window. Sleeve front webs / drop strength need analysis and physical trials.'
    ]
    for j,t in enumerate(notes):s.text(16,103+5.25*j,t,2.5)
    s.dimh(18,118,190,'100 mm scale check')
    s.save('cross-sections-1to1.svg')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    raise SystemExit('Historical Phase 3 generator: minimum 3.5-inch reset supersedes this layout. Use display_reset.py.')
