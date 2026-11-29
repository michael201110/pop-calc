"""Readable engineering placement overview from saved native manifest, no raster art."""
from pathlib import Path
import csv,json,html
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase7'
D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1100" viewBox="0 0 200 220">', '<rect width="200" height="220" fill="#f6f8fa"/>','<style>text{font-family:Arial,sans-serif;fill:#172b4d}.small{font-size:2.4px}.body{font-size:3px}.title{font-size:5px;font-weight:bold}</style>']
def text(x,y,t,cls='body'):
    size={'body':3,'small':2.4,'title':5}[cls]
    weight='bold' if cls=='title' else 'normal'
    s.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="#172b4d">{html.escape(t)}</text>')
text(8,10,'pop!calc / native PCB placement','title');text(8,16,'ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE')
s.append('<g transform="translate(8,24)"><rect width="95" height="180" fill="white" stroke="#172b4d" stroke-width=".35"/>')
colors={'main':'#2779bd','keyboard':'#349875','usb':'#985eac','service':'#dc8b29'}
for name,b in D['boards'].items():
    pts=' '.join(f'{x},{y}' for x,y in b['outline'])
    s.append(f'<polygon points="{pts}" fill="{colors[name]}" fill-opacity=".09" stroke="{colors[name]}" stroke-width=".35"/>')
    for f in b['footprints']:
        if f['reference']=='U1':
            s.append(f'<rect x="{f["x"]-12.5}" y="{f["y"]-12.5}" width="25" height="25" fill="#2779bd" fill-opacity=".3" stroke="#2779bd" stroke-width=".2"/>');text(f['x']-3,f['y'],'U1')
        elif f['reference'].startswith('D'):
            x,y,w,h=f['bbox_xy'];s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#349875" fill-opacity=".6"/>')
        else:s.append(f'<circle cx="{f["x"]}" cy="{f["y"]}" r=".5" fill="#2779bd"/>')
for k in csv.DictReader((HW/'docs/keyboard-mapping.csv').open()):
    x=float(k['centre_x_mm']);y=float(k['centre_y_mm']);r=float(k['width'])/2
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="white" fill-opacity=".65" stroke="#728191" stroke-width=".15"/>')
    text(x-2.3,y+.65,k['switch'],'small')
s.append('<rect x="4.095" y="10" width="86.81" height="51.52" fill="none" stroke="#d17b28" stroke-width=".2" stroke-dasharray="1 1"/>')
s.append('<rect x="17" y="88" width="52" height="72" fill="none" stroke="#d17b28" stroke-width=".2" stroke-dasharray="1 1"/>')
s.append('</g>')
lines=[('Coordinates','Device top-left; X right, Y down.'),('Exterior','95 W × 180 H × 14 D mm'),('Main PCB','6 layers; Z6.6–8.2 mm'),('Keyboard','4 layers; Z3.0–4.6 mm'),('USB / service','4 layers; conditional empty boards'),('Placement','55 refs / 191 pads verified'),('Missing','133 refs globally unplaced'),('Routing','0 tracks / vias / zones'),('DRC','53 unconnected connection items'),('Parity','182 absent from main PCB'),('Mechanics','6 STEP exports reopened'),('Rigid envelope','No collisions in checked paths'),('Unresolved','Cables, switches, battery, power'),('Release','NOT READY for populated PCB')]
y=30
for title,value in lines:
    text(111,y,title);text(111,y+4,value,'small');y+=12
text(8,212,'Outlines/placed parts: native KiCad data. Orange dashed: LCD and pack envelopes.','small')
s.append('</svg>');(V/'placement-overview.svg').write_text('\n'.join(s),encoding='utf8')
print('Engineering placement overview written')
