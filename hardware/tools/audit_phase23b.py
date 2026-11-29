"""Fresh netlist/immutable-file and review-circuit audit. No source mutations."""
from pathlib import Path
import json,csv,hashlib,sexpdata as sx
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase23b';P=H/'rev1/proposals/phase23b'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
mutable={'hardware/rev1/component-decisions.csv','hardware/docs/component-selection.md'}
base=json.loads((V/'baseline-hashes.json').read_text());preserved=[]
for path,digest in base.items():
 if path not in mutable:assert sha(R/path)==digest,path;preserved.append(path)
def net(path):
 d=sx.loads(path.read_text(encoding='utf8'))
 comps={one(c,'ref')[1]:(one(c,'value')[1],one(c,'footprint')[1] if any(tag(z)=='footprint' for z in c) else '') for c in one(d,'components')[1:]}
 nodes={(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1] for n in one(d,'nets')[1:] for z in n if tag(z)=='node'}
 return d,comps,nodes
a,ac,an=net(V/'baseline.net');b,bc,bn=net(V/'final.net');assert ac==bc and an==bn
r,rc,rn=net(V/'review.net')
expected={'1':'DATA_CS_N','2':'DATA_DO','3':'DATA_WP_N','4':'GND','5':'DATA_DI','6':'DATA_CLK','7':'DATA_HOLD_N','8':'+3V3','9':'GND'}
for pin,n in expected.items():assert rn['U401',pin]=='/'+n
for ref,a,b in [('R401','+3V3','DATA_CS_N'),('R402','+3V3','DATA_WP_N'),('R403','+3V3','DATA_HOLD_N'),('R407','+3V3','HOST_MISO'),('R404','HOST_CLK','DATA_CLK'),('R405','HOST_MOSI','DATA_DI'),('R406','DATA_DO','HOST_MISO'),('C401','+3V3','GND'),('C402','+3V3','GND')]:
 assert rn[ref,'1']=='/'+a and rn[ref,'2']=='/'+b
bom=list(csv.DictReader((P/'bom.csv').open(encoding='utf8')));assert len(bom)==10
for x in bom:assert rc[x['reference']]==(x['value'],x['footprint'])
for pad in ('27','28','61','81'):assert ('U1',pad) not in bn or 'unconnected' in bn['U1',pad].lower(),(pad,bn.get(('U1',pad)))
def erc(path):
 d=json.loads(path.read_text());v=[x for s in d['sheets'] for x in s['violations']];return {k:sum(x['severity']==k for x in v) for k in ('error','warning')}
e=erc(V/'review-erc.json');prod=erc(V/'production-erc.json');assert e=={'error':0,'warning':0};assert prod=={'error':0,'warning':150}
assert json.loads((V/'native-audit.json').read_text())['result']=='PASS'
out=dict(result='PASS',immutable_files_preserved=len(preserved),allowed_existing_edits=sorted(mutable),production_components=len(ac),production_pin_memberships=len(an),production_connectivity_identical=True,review_parts=10,review_flash_and_passive_pin_nets_verified=True,production_GPIOs_remain_NC=True,review_ERC=e,production_ERC=prod,physical_testing=False)
(V/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
