"""Independent Phase19C acceptance. Tests partial closure, never release approval."""
from pathlib import Path
import collections,csv,hashlib,json,math
import sexpdata as sx
H=Path(__file__).resolve().parents[1];V=H/'validation/phase19c'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def net(path):
    d=sx.loads(path.read_text(encoding='utf8'));nodes={}
    for z in one(d,'nets')[1:]:
        for item in z:
            if tag(item)=='node':
                key=(one(item,'ref')[1],str(one(item,'pin')[1]));assert key not in nodes;nodes[key]=one(z,'name')[1]
    return nodes,{one(z,'ref')[1]:z for z in one(d,'components')[1:]}
old,oc=net(V/'before.net');nodes,comps=net(V/'final.net')
assert old==nodes and len(nodes)==554 and set(oc)==set(comps) and len(comps)==200
changed=[]
for ref in oc:
    assert one(oc[ref],'value')[1]==one(comps[ref],'value')[1]
    fp=lambda c:next((z[1] for z in c if tag(z)=='footprint'),'')
    if fp(oc[ref])!=fp(comps[ref]):changed.append(ref)
assert changed==['U4'],changed
before=json.loads((V/'before-hashes.json').read_text())
protected=['hardware/popcalc.kicad_pcb','hardware/popcalc.kicad_pro','hardware/popcalc.kicad_sch',
    'hardware/libraries/symbols/popcalc.kicad_sym','hardware/docs/gpio-plan.json','hardware/docs/module-pin-map.csv']
for name in protected:assert sha(H.parent/name)==before[name],name
for name in ['processor','camera','display','keypad','usb','debug','exam']:
    rel=f'hardware/schematics/{name}.kicad_sch';assert sha(H.parent/rel)==before[rel]
for name in ['power','storage']:
    def structural(path):
        d=sx.loads(path.read_text(encoding='utf8'));d=[z for z in d if tag(z)!='text']
        for z in d:
            if tag(z)=='symbol':
                props={p[1]:p for p in z if tag(p)=='property'}
                if props.get('Reference',[0,0,0])[2]=='U4':props['Footprint'][2]=''
        return d
    assert structural(H/f'schematics/{name}.kicad_sch')==structural(V/f'before/schematics/{name}.kicad_sch')
# Important inherited electrical contracts, verified on the final netlist.
same=lambda *ns:len({nodes[n] for n in ns})==1
assert same(('U2','4'),('JP1','1'),('R3','2')) and same(('R3','1'),('U2','10'))
assert nodes['JP1','1']!=nodes['JP1','2'] and same(('JP1','2'),('U2','8'))
assert same(('U4','7'),('U4','8')) and same(('U4','12'),('U4','13'))
assert nodes['U4','9']!=nodes['U4','10']!=nodes['U4','11']
for ref,pad in [('R46','P3'),('R47','P7'),('R48','P8'),('R49','P1'),('R50','P2')]:
    assert same((ref,'1'),('J5','P4')) and same((ref,'2'),('J5',pad))
assert nodes['U1','66'].startswith('unconnected-') # No short of LDO output to system3.3V.
assert same(('J5','CD'),('R51','2'),('U1','81')) and nodes['J5','CD']!=nodes['J5','P2']
# Independent dimensional checks on generated mask/stencil geometry.
f=sx.loads((H/'libraries/footprints/popcalc.pretty/Texas_RNM0015A_TPS63070_2.5x3mm.kicad_mod').read_text())
pads={z[1]:z for z in f if tag(z)=='pad'};assert set(pads)=={str(i) for i in range(1,16)}
polys=collections.defaultdict(list)
for z in f:
    if tag(z)=='fp_poly':polys[one(z,'layer')[1]].append([(p[1],p[2]) for p in one(z,'pts')[1:]])
assert len(polys['F.Mask'])==13 and len(polys['F.Paste'])==16
def bounds(q):return min(x for x,y in q),min(y for x,y in q),max(x for x,y in q),max(y for x,y in q)
def area(q):return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(q,q[1:]+q[:1])))/2
mask=polys['F.Mask'];paste=polys['F.Paste']
expected=[(-1.5,-.925,-.8,-.575),(.1,.375,1.45,.625),(-.25,-.125,1.45,.125),(.15,1.1,.9,1.7)]
for expected_bounds in expected:
    assert min(max(abs(a-b) for a,b in zip(bounds(q),expected_bounds)) for q in mask)<.0001
coverage=[]
for y in [-.5,0,.5]:
    m=next(q for q in mask if abs((bounds(q)[1]+bounds(q)[3])/2-y)<.001)
    apertures=[q for q in paste if abs((bounds(q)[1]+bounds(q)[3])/2-y)<.001]
    ratio=sum(area(q) for q in apertures)/area(m);assert len(apertures)==2 and .83<ratio<.86
    coverage.append({'pad':{-.5:11,0:10,.5:9}[y],'paste_area_ratio':ratio})
fixture=json.loads((V/'rnm15-fixture-drc.json').read_text())
assert not fixture['unconnected_items'] and len(fixture['violations'])==2
assert all(z['type']=='clearance' and 'actual 0.1500 mm' in z['description'] for z in fixture['violations'])
counts={}
for name,expected in [('erc-before',150),('erc-final',150),('erc-expanded-before',156),('erc-expanded-final',156)]:
    d=json.loads((V/(name+'.json')).read_text());items=[z for sh in d['sheets'] for z in sh['violations']]
    assert len(items)==expected and all(z['severity']=='warning' for z in items)
    counts[name]=dict(collections.Counter(z['type'] for z in items))
drc=json.loads((V/'pcb-drc.json').read_text());assert not drc['violations'] and len(drc['unconnected_items'])==341 and len(drc['schematic_parity'])==52
with (V/'footprint-pad-audit.csv').open(newline='') as p:rows=list(csv.DictReader(p))
assert sum(z['load_status'].startswith('LOADED') for z in rows)==190
assert sum(z['load_status']=='UNASSIGNED' for z in rows)==10
report={'status':'PASS within documented partial scope','unchanged_nodes':554,'components':200,
 'footprint_assignment_changes':changed,'ERC':counts,'PCB_unchanged':True,'settings_unchanged':True,
 'native_loaded_pin_coverage':190,'unassigned':10,'stencil_exposed_pad_coverage':coverage,
 'fixture_DRC':'Two legitimate0.15mm pad-gap conflicts with0.20mm rules, preserved',
 'SD_resolution':'BLOCKED: sequenced isolation/supply solution needs designer approval',
 'physical_tests':False,'charging_enabled':False,'flash_configuration_changed':False}
(V/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
