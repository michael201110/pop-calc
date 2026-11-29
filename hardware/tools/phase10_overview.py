"""Native manifest/copper engineering drawing; original Phase7 drawing preserved."""
from pathlib import Path
import csv,json,html
HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase10'
D=json.loads((V/'native-board-manifest.json').read_text(encoding='utf8'));A=json.loads((V/'final-audit.json').read_text())
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1100" viewBox="0 0 200 220">','<rect width="200" height="220" fill="#f6f8fa"/>']
def text(x,y,t,size=3):s.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="#172b4d">{html.escape(t)}</text>')
text(8,10,'pop!calc / Rev A engineering placement',5);text(8,16,'ENGINEERING PREVIEW — NOT RELEASED FOR MANUFACTURE')
s.append('<g transform="translate(8,24)"><rect width="95" height="180" fill="white" stroke="#172b4d" stroke-width=".35"/>')
colors={'main':'#2779bd','keyboard':'#349875','usb':'#985eac','service':'#dc8b29'}
for name,b in D['boards'].items():
    pts=' '.join(f'{x},{y}' for x,y in b['outline']);s.append(f'<polygon points="{pts}" fill="{colors[name]}" fill-opacity=".08" stroke="{colors[name]}" stroke-width=".3"/>')
for k in csv.DictReader((HW/'docs/keyboard-mapping.csv').open()):
    x=float(k['centre_x_mm']);y=float(k['centre_y_mm']);r=float(k['width'])/2
    s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#9da9b5" stroke-width=".12"/>');text(x-2.3,y+3,k['switch'],1.6)
for name,b in D['boards'].items():
    for f in b['footprints']:
        ref=f['reference']
        if ref=='U1':s.append(f'<rect x="{f["x"]-12.5}" y="{f["y"]-12.5}" width="25" height="25" fill="#2779bd" fill-opacity=".3"/>');text(f['x']-3,f['y'],'U1')
        elif ref.startswith('D') or ref.startswith('SW'):
            x,y,w,h=f['bbox_xy'];s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{colors[name]}" fill-opacity=".15" stroke="{colors[name]}" stroke-width=".08"/>')
        else:s.append(f'<circle cx="{f["x"]}" cy="{f["y"]}" r=".5" fill="#2779bd"/>')
for t in json.loads((V/'track-segments.json').read_text()):
    x,y=t['start'];xx,yy=t['end'];s.append(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="#b84c3d" stroke-width="{t["width_mm"]}"/>')
s.append('<rect x="4.095" y="10" width="86.81" height="51.52" fill="none" stroke="#d17b28" stroke-width=".2" stroke-dasharray="1 1"/><rect x="17" y="88" width="52" height="72" fill="none" stroke="#d17b28" stroke-width=".2" stroke-dasharray="1 1"/></g>')
lines=[('Exterior','95 W × 180 H × 14 D mm'),('Architecture','Main / keyboard / USB / service'),('Placement',f'{A["placed"]} refs / {A["pad_nets_checked"]} pads checked'),('Missing',f'{A["unplaced"]} references globally unplaced'),('New routing','98 local switch-terminal links'),('Copper','294 segments; no power/HS routing'),('DRC','144 unconnected connection items'),('Main parity','182 missing on main only'),('Mechanics','6 STEP exports reopened'),('Rigid envelopes','No collisions in checked paths'),('Tolerance gates','Four fits have no positive margin'),('Release','BLOCKED for populated prototype')]
y=31
for a,b in lines:text(111,y,a);text(111,y+4,b,2.4);y+=14
text(8,212,'Red: verified same-pin switch links. Orange dashed: display and pack allocations.',2.4)
s.append('</svg>');(V/'placement-overview.svg').write_text('\n'.join(s),encoding='utf8')
