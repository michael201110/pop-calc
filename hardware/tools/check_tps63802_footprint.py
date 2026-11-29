"""Native pcbnew verification for the isolated TPS63802 DLA0010A candidate land."""
import json
from pathlib import Path
import pcbnew as pcb

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/panel-supply-closure'
FP_NAME='TPS63802_DLA0010A_REVIEW'
L_FP_NAME='L_Coilcraft_XFL4015_REVIEW'
fp=pcb.FootprintLoad(str((P/'TPS63802_Review.pretty').resolve()),FP_NAME)
assert fp, 'KiCad pcbnew could not load candidate footprint'
pads=list(fp.Pads())
assert len(pads)==11
by_number={}
for pad in pads: by_number.setdefault(pad.GetNumber(),[]).append(pad)
assert set(by_number)=={str(i) for i in range(1,11)} and len(by_number['8'])==2
def mm(x): return round(pcb.ToMM(x),4)
rows={}
for number in range(1,6):
    pad=by_number[str(number)][0]
    y=-1+(number-1)*.5
    rows[number]={'xy_mm':[mm(pad.GetPosition().x),mm(pad.GetPosition().y)],
                  'size_mm':[mm(pad.GetSize().x),mm(pad.GetSize().y)]}
    assert rows[number]=={'xy_mm':[-.9,y],'size_mm':[.9,.25]}
for number in range(6,11):
    pad=by_number[str(number)][0]
    y=1-(number-6)*.5
    rows[number]={'xy_mm':[mm(pad.GetPosition().x),mm(pad.GetPosition().y)],
                  'size_mm':[mm(pad.GetSize().x),mm(pad.GetSize().y)]}
    assert rows[number]=={'xy_mm':[.75,y],'size_mm':[.6,.25]}
ep=next(p for p in by_number['8'] if mm(p.GetSize().x)==1.3)
rows['EP-pad8']={'xy_mm':[mm(ep.GetPosition().x),mm(ep.GetPosition().y)],'size_mm':[mm(ep.GetSize().x),mm(ep.GetSize().y)]}
assert rows['EP-pad8']=={'xy_mm':[.55,0.0],'size_mm':[1.3,.25]}
assert ep.GetLayerSet().Contains(pcb.F_Cu) and ep.GetLayerSet().Contains(pcb.F_Mask)
assert not ep.GetLayerSet().Contains(pcb.F_Paste)
paste=[]
for item in fp.GraphicalItems():
    if item.GetLayer()==pcb.F_Paste:
        box=item.GetBoundingBox(); x1=mm(box.GetX()); y1=mm(box.GetY()); x2=mm(box.GetRight()); y2=mm(box.GetBottom())
        paste.append([x1,y1,x2,y2])
assert len(paste)==2,paste
paste.sort()
assert paste==[[-.1,-.125,.45,.125],[.65,-.125,1.2,.125]],paste
result={'status':'PASS: native footprint loaded and candidate land/paste geometry matches TI DLA0010A drawing dimensions',
        'source':'TI TPS63802 Rev D datasheet physical pp35-37, DLA0010A drawing 4223750/D',
        'pads_total':len(pads),'signal_pad_numbers':'1-10','pad8_count':len(by_number['8']),
        'pads':rows,'F.Paste_apertures_mm':paste,
        'EP_stencil_coverage_nominal_percent':round(2*.55*.25/(1.3*.25)*100,2),
        'TI_stated_pad8_coverage_percent':83,
        'review_note':'Geometric area calculation differs slightly from TI rounded 83% statement; candidate preserves the explicit two-aperture pattern.'}
out=Path('D:/popcalc-offload/panel-supply-closure-20261026/footprint-check.json')
out.write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))

lfp=pcb.FootprintLoad(str((P/'TPS63802_Review.pretty').resolve()),L_FP_NAME)
assert lfp, 'KiCad pcbnew could not load the isolated Coilcraft XFL4015 footprint'
lpads={p.GetNumber():p for p in lfp.Pads()}
assert set(lpads)=={'1','2'}
land_rows={}
for number,x in [('1',-1.7),('2',1.7)]:
    pad=lpads[number]
    land_rows[number]={'xy_mm':[mm(pad.GetPosition().x),mm(pad.GetPosition().y)],
                       'size_mm':[mm(pad.GetSize().x),mm(pad.GetSize().y)]}
    assert land_rows[number]=={'xy_mm':[x,0.0],'size_mm':[2.37,.98]}
lresult={'status':'PASS: native XFL4015 review footprint loads and both land pads match Coilcraft Doc 769-1 recommended geometry',
         'source':'Coilcraft XFL4015 datasheet Doc 769-1, p.2',
         'pads':land_rows,'footprint':'TPS63802_Review:'+L_FP_NAME,
         'review_note':'Custom isolated footprint; confirm package orientation and layout against supplier drawing before board use.'}
out.with_name('inductor-footprint-check.json').write_text(json.dumps(lresult,indent=2),encoding='utf8')
print(json.dumps(lresult,indent=2))
