"""Extract closed TI mask/stencil vector contours; never edits KiCad sources."""
from pathlib import Path
import hashlib,json,math
import pymupdf
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19c'
p=H/'datasheets/tps63070.pdf'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='a88ef66f3493156ff6e7da0849de0e0e1068647f2553d08c1844d4a90c5c65ef'
doc=pymupdf.open(p);out={}
for page,label,color in [(39,'mask',(.43,.95,0.)),(40,'paste',(1.,0.,0.))]:
    pieces=[]
    for drawing in doc[page].get_drawings():
        if not drawing['color'] or max(abs(a-b) for a,b in zip(drawing['color'],color))>.01:continue
        if page==39 and not (200<drawing['rect'].x0<390 and 165<drawing['rect'].y0<380):continue
        for item in drawing['items']:
            if item[0]=='l':q=[tuple(item[1]),tuple(item[2])]
            elif item[0]=='c':
                a,b,c,d=item[1:];q=[]
                for i in range(25):
                    t=i/24;u=1-t
                    q.append((u**3*a.x+3*u*u*t*b.x+3*u*t*t*c.x+t**3*d.x,
                              u**3*a.y+3*u*u*t*b.y+3*u*t*t*c.y+t**3*d.y))
            else:raise ValueError(item)
            if math.dist(q[0],q[-1])>.00001:pieces.append(q)
    loops=[]
    while pieces:
        q=pieces.pop(0)
        while math.dist(q[0],q[-1])>.03:
            candidates=[(math.dist(q[-1],z[end]),i,end) for i,z in enumerate(pieces) for end in [0,-1]]
            distance,i,end=min(candidates,default=(999,0,0));assert distance<.03
            z=pieces.pop(i);q.extend(list(reversed(z))[1:] if end==-1 else z[1:])
        loops.append(q)
    out[label]=loops
assert len(out['mask'])==13 and len(out['paste'])==16
(V/'ti-land-extraction.json').write_text(json.dumps(out,indent=2)+'\n')
print('13 closed mask and16 stencil contours extracted; no inferred electrical endpoints.')
