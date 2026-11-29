"""Check Phase 3 preservation and geometry against saved pre-edit evidence.

Export the current netlist / ERC first. Requires sexpdata.
"""
if __name__ == '__main__':
    raise SystemExit('Historical Phase 3 audit; active display-reset geometry uses display_reset.py. Saved Phase 3 evidence is retained.')
from pathlib import Path
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import sexpdata as sx
from mechanical_phase3 import CONFIGS, keys_for, overlap, KEY_TOP, KEY_BOTTOM

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'validation/phase3-baseline'
def tag(x):return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k):return next(y for y in x if tag(y)==k)
def read(p):return sx.loads(p.read_text(encoding='utf-8-sig'))
manifest=json.loads((BASE/'native-sha256.json').read_text())
unchanged=[]
for name,digest in manifest.items():
    if Path(name).as_posix()=='schematics/display.kicad_sch':continue
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    unchanged.append(name)
a=read(BASE/'display.kicad_sch');b=read(ROOT/'schematics/display.kicad_sch')
assert [x for x in a if tag(x)!='text']==[x for x in b if tag(x)!='text']
at=[x for x in a if tag(x)=='text'];bt=[x for x in b if tag(x)=='text']
assert len(at)==len(bt)
for x,y in zip(at,bt):assert x[:1]+x[2:]==y[:1]+y[2:]
changed_text_nodes=sum(x[1]!=y[1] for x,y in zip(at,bt))

def topology(p):
    t=read(p)
    nets={str(one(n,'name')[1]):sorted((str(one(z,'ref')[1]),str(one(z,'pin')[1]))
          for z in n if tag(z)=='node') for n in one(t,'nets')[1:]}
    return nets,one(t,'components'),one(t,'libparts'),one(t,'libraries')
old=topology(BASE/'popcalc.net');new=topology(ROOT/'validation/popcalc.net')
assert old==new,'Electrical net/component/library content changed'

layouts=[]
for c in CONFIGS:
    keys=keys_for(c)
    assert len(keys)==49
    assert {k['switch'] for k in keys}=={f'SW{i}' for i in range(1,50)}
    assert {(k['matrix_row'],k['matrix_column']) for k in keys}=={(r,c) for r in range(1,8) for c in range(1,8)}
    assert all(not overlap(x,y) for i,x in enumerate(keys) for y in keys[i+1:])
    bottom=max(k['y']+k['height'] for k in keys)
    layouts.append({'name':c['name'],'count':len(keys),'pairwise_overlap':False,
                    'height':round(bottom-KEY_TOP,3),'fits_height':bottom<=KEY_BOTTOM})
assert [x['fits_height'] for x in layouts]==[True,True,False]
for name,size,n in [('front-panel-1to1.svg',(210,297),49),('layout-comparison-1to1.svg',(420,297),147),('cross-sections-1to1.svg',(297,210),0)]:
    t=ET.parse(ROOT/'mechanical'/name).getroot()
    assert t.attrib['width']==f'{size[0]}mm' and t.attrib['height']==f'{size[1]}mm'
    assert [float(x) for x in t.attrib['viewBox'].split()]==[0,0,*size]
    # Only physical keycaps use radius1; no other rectangle has this radius.
    assert sum(z.attrib.get('rx')=='1' for z in t.findall('{http://www.w3.org/2000/svg}rect'))==n

erc=(ROOT/'validation/erc.rpt').read_text(encoding='utf8')
counts={k:len(re.findall(r'^\s*;\s*'+k+r'\s*$',erc,re.MULTILINE|re.IGNORECASE)) for k in ['error','warning']}
assert counts=={'error':0,'warning':221},counts
result={'status':'PASS','unchanged_native_files':unchanged,
        'display_only_free_text_changed':True,'changed_text_nodes':changed_text_nodes,
        'netlist_components_libraries_and_all_nets_identical':True,'net_count':len(new[0]),
        'layouts':layouts,'svg_physical_units_verified':True,'erc':counts,
        'scope':'Static geometry and electrical-preservation checks. No comfort, flex, 3D assembly or physical operating verification.'}
(ROOT/'validation/phase3-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
