"""Build the selected TPS63070RNMR land pattern from TI4222000/B.

Run once after preserving the Phase19C checkpoint. PCB is never opened.
Mask/paste contours are transcribed from the manufacturer's vector drawing.
"""
from pathlib import Path
import hashlib,json,math
import sexpdata as sx

H=Path(__file__).resolve().parents[1];V=H/'validation/phase19c'
name='Texas_RNM0015A_TPS63070_2.5x3mm'
dest=H/f'libraries/footprints/popcalc.pretty/{name}.kicad_mod'
assert not dest.exists()
raw=json.loads((V/'ti-land-extraction.json').read_text())
# Independent dimension anchors: board drawing20:1; stencil30:1.
scales={'mask':20*72/25.4,'paste':30*72/25.4}
origins={'mask':(300.041,271.333),'paste':(298.676,330.081)}
shapes={k:[[(round((x-origins[k][0])/scales[k],5),round((y-origins[k][1])/scales[k],5))
             for x,y in q] for q in raw[k]] for k in ['mask','paste']}
assert len(shapes['mask'])==13 and len(shapes['paste'])==16
bounds=lambda q:(min(x for x,y in q),min(y for x,y in q),max(x for x,y in q),max(y for x,y in q))
area=lambda q:abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(q,q[1:]+q[:1])))/2

text=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")',
 '(descr "Selected TPS63070RNMR; TI RNM0015A4222000/B03/2020.15 terminals, no invented EP16. Mixed NSMD/SMD; source stencil0.125mm.7/8 and12/13 copper deliberately common; assembly approval separate.") (attr smd)',
 '(fp_text reference "REF**" (at 0 -2.3) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_text value "TPS63070RNMR" (at 0 2.3) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))']

def rectpad(n,x,y,w,h):
    text.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu") (roundrect_rratio {.05/min(w,h)}))')
for n,y in [(1,-.75),(2,-.25),(3,.25),(4,.75)]:rectpad(n,-1.15,y,.6,.25)
for n,x,y in [(5,-.725,1.4),(6,-.225,1.4),(14,-.225,-1.4),(15,-.725,-1.4)]:rectpad(n,x,y,.25,.6)
for n,x,y,w in [(9,.775,.5,1.45),(10,.6,0,1.8),(11,.775,-.5,1.45)]:rectpad(n,x,y,w,.35)

def rounded_rect(x,y,w,h,r=.05):
    q=[]
    for cx,cy,a in [(x+w/2-r,y-h/2+r,-90),(x+w/2-r,y+h/2-r,0),
                    (x-w/2+r,y+h/2-r,90),(x-w/2+r,y-h/2+r,180)]:
        for i in range(17):
            t=math.radians(a+90*i/16);q.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return q

def half(q,xcut,left):
    out=[]
    for a,b in zip(q,q[1:]+q[:1]):
        ain=(a[0]<=xcut) if left else (a[0]>=xcut)
        bin=(b[0]<=xcut) if left else (b[0]>=xcut)
        if ain:out.append(a)
        if ain!=bin:
            t=(xcut-a[0])/(b[0]-a[0]);out.append((xcut,a[1]+t*(b[1]-a[1])))
    return out

for y,pair in [(1.4,[7,8]),(-1.4,[13,12])]:
    whole=rounded_rect(.525,y,.85,.7)
    for n,left,anchor in [(pair[0],True,.3),(pair[1],False,.75)]:
        q=half(whole,.525,left)
        pts=' '.join(f'(xy {x-anchor:.6f} {yy-y:.6f})' for x,yy in q)
        text.append(f'(pad "{n}" smd custom (at {anchor} {y}) (size .05 .05) (layers "F.Cu") (options (clearance outline) (anchor rect)) (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))')
    assert abs(sum(area(half(whole,.525,left)) for left in [True,False])-area(whole))<1e-10

for key,layer in [('mask','F.Mask'),('paste','F.Paste')]:
    for q in shapes[key]:
        pts=' '.join(f'(xy {x:.5f} {y:.5f})' for x,y in q)
        text.append(f'(fp_poly (pts {pts}) (stroke (width 0) (type default)) (fill solid) (layer "{layer}"))')
text.extend(['(fp_rect (start -1.25 -1.5) (end 1.25 1.5) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_circle (center -1.05 -.75) (end -.95 -.75) (stroke (width .08) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -1.75 -1.95) (end 1.85 1.95) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_line (start -1.6 -1.85) (end -1.2 -1.85) (stroke (width .12) (type default)) (layer "F.SilkS"))',')'])
dest.write_text('\n'.join(text)+'\n',encoding='utf8')

tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
p=H/'schematics/power.kicad_sch';d=sx.loads(p.read_text(encoding='utf8'));found=0
for z in d:
    if tag(z)=='symbol':
        props={v[1]:v for v in z if tag(v)=='property'}
        if props.get('Reference',[0,0,0])[2]=='U4':
            assert props['Footprint'][2]=='';props['Footprint'][2]='popcalc:'+name;found+=1
    if tag(z)=='text':z[1]=z[1].replace('RNM15 footprint pending; Coilcraft XFL4020 lands reviewed.',
        'RNM15 mixed copper/mask/paste and Coilcraft lands transcribed; assembly qualification pending.')
assert found==1;p.write_text(sx.dumps(d)+'\n',encoding='utf8')
report={'part':'Existing TPS63070RNMR; no substitution','source':'https://www.ti.com/lit/ds/symlink/tps63070.pdf',
 'source_sha256':hashlib.sha256((H/'datasheets/tps63070.pdf').read_bytes()).hexdigest(),
 'drawing':'4222000/B03/2020; PDF pages39–41','copper':'15 numbered pads;7/8=VOUT,12/13=VIN each share a split common copper land',
 'mask_contours':len(shapes['mask']),'paste_contours':len(shapes['paste']),
 'mask_bounds_mm':[bounds(q) for q in shapes['mask']], 'paste_bounds_mm':[bounds(q) for q in shapes['paste']],
 'paste_area_mm2':[area(q) for q in shapes['paste']],
 'stencil_mm':.125,'courtyard':'project allowance, not a vendor assembly guarantee',
 'remaining':'Assembly-house mask registration/stencil review, actual soldering/thermal and layout qualification',
 'PCB_modified':False}
(V/'rnm15-review.json').write_text(json.dumps(report,indent=2)+'\n')
print('Assigned selected U4 manufacturer-derived RNM15 footprint; connectivity unchanged.')
