from pathlib import Path
import csv,json,hashlib,xml.etree.ElementTree as E,itertools
H=Path('hardware');P=H/'mechanical/keypad-spacing-review';P.mkdir(parents=True,exist_ok=True)
src=H/'mechanical/key-coordinates-hothmi.csv';svg=H/'mechanical/front-hothmi-1to1.svg'
(P/'before').mkdir(exist_ok=True)
for p in [src,svg]:
 b=P/'before'/p.name
 if not b.exists():b.write_bytes(p.read_bytes())
rows=list(csv.DictReader(src.open(encoding='utf8',newline='')));old={r['switch']:r.copy() for r in rows}
for r in rows:
 y=float(r['y'])
 if r['group']=='numerical':new=124.52+round((y-120.52)/12)*13
 else:new=66.52+round((y-66.52)/10.5)*11.5
 r['y']=f'{new:.2f}'
assert len(rows)==49
for r in rows:
 for k in old[r['switch']]:
  if k!='y':assert r[k]==old[r['switch']][k]
for a,b in itertools.combinations(rows,2):
 ax,ay,aw,ah=map(float,[a['x'],a['y'],a['width'],a['height']]);bx,by,bw,bh=map(float,[b['x'],b['y'],b['width'],b['height']])
 assert ax+aw<=bx or bx+bw<=ax or ay+ah<=by or by+bh<=ay
with (P/'key-coordinates-proposed.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
ns='http://www.w3.org/2000/svg';E.register_namespace('',ns)
root=E.fromstring(svg.read_text(encoding='utf8'));items=list(root);changed=0
lookup={r['switch']:r for r in rows}
for i,node in enumerate(items):
 ref=node.get('data-switch')
 if not ref:continue
 delta=float(lookup[ref]['y'])-float(old[ref]['y']);node.set('y',str(float(node.get('y'))+delta));text=items[i+1]
 assert text.tag=='{'+ns+'}text';text.set('y',str(float(text.get('y'))+delta));changed+=1
assert changed==49
# Use actual circle primitives: avoid rounded-rectangle approximation in SVG rasterisers.
for node in root:
 if not node.get('data-switch'):continue
 assert node.tag=='{'+ns+'}rect'
 x,y,w,h=(float(node.get(k)) for k in ('x','y','width','height'))
 assert abs(w-h)<1e-9
 node.tag='{'+ns+'}circle'
 for k in ('x','y','width','height','rx','ry'):node.attrib.pop(k,None)
 node.set('cx',str(x+w/2));node.set('cy',str(y+h/2));node.set('r',str(w/2))
assert len([n for n in root if n.tag=='{'+ns+'}circle' and n.get('data-switch')])==49
root.set('viewBox','54.5 38 101 190');root.set('width','101mm');root.set('height','190mm')
root.find('{'+ns+'}title').text='pop!calc - expanded vertical keypad spacing review; PCB unchanged'
E.ElementTree(root).write(P/'keypad-spaced-preview.svg',encoding='utf-8',xml_declaration=True)
last=max(float(r['y'])+float(r['height']) for r in rows)
out=dict(status='REVIEW_LAYOUT_ONLY; canonical key CSV, PCB and Fusion unchanged',keys=49,upper_pitch_before_mm=10.5,upper_pitch_after_mm=11.5,numeric_pitch_before_mm=12,numeric_pitch_after_mm=13,bottom_row_shift_down_mm=7,bottom_key_edge_mm=last,bottom_body_margin_mm=180-last,front_USB_outline_gap_mm=176.5-last,no_2D_key_overlaps=True,unchanged=['X','diameters','matrix','identity','labels','top row','95x180x14 envelope'],source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src,svg]})
(P/'checks.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(json.dumps(out,indent=2))

import pymupdf as fitz
doc=fitz.open(P/'keypad-spaced-preview.svg')
doc[0].get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(P/'keypad-spaced-preview.png')
