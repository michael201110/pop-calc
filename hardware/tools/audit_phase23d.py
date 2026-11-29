"""Validate the standalone firmware artifacts and isolated schematic study."""
from pathlib import Path
import json,hashlib,csv,re,sexpdata as sx
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase23d';A=R/'firmware/diagnostics/flash23d'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((V/'baseline-hashes.json').read_text())
for name,digest in base.items():assert sha(R/name)==digest,name
for name,digest in json.loads((H/'validation/phase23b/manifest.json').read_text())['new_sources_and_outputs'].items():
 if name.startswith('hardware/rev1/proposals/phase23b/'):assert sha(R/name)==digest,name
# Exact component and pin memberships, ignoring export timestamps/UUID metadata.
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
def net(path):
 d=sx.loads(path.read_text(encoding='utf8'));c={one(z,'ref')[1]:z for z in one(d,'components')[1:]}
 nodes={(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1] for n in one(d,'nets')[1:] for z in n if tag(z)=='node'}
 sig={r:(one(z,'value')[1],one(z,'footprint')[1] if any(tag(y)=='footprint' for y in z) else '') for r,z in c.items()}
 return c,nodes,sig
c,p,sig=net(V/'production.net');old=net(H/'validation/phase23c/production.net');assert p==old[1] and sig==old[2]
dc,dp,ds=net(V/'display.net')
expect={'6':'VCI_QUALIFIED_PENDING','7':'IOVCC_QUALIFIED_PENDING','8':'GND','9':'DSI_DATAP1','10':'DSI_DATAN1','11':'GND','12':'DSI_CLKP','13':'DSI_CLKN','14':'GND','15':'DSI_DATAP0','16':'DSI_DATAN0','17':'GND','18':'RESET_IOVCC_PENDING','19':'BL_FB_LED_K','20':'BL_LED_A','MP':'GND'}
for pin,n in expect.items():assert dp['J501',pin]=='/'+n
for i in range(1,6):assert ('J501',str(i)) not in dp or 'unconnected' in dp['J501',str(i)].lower()
for pin,n in {'1':'BL_3V3_REVIEW','2':'LCD_BL_PWM_REVIEW','3':'BL_SW','4':'GND','5':'BL_COMP','6':'BL_FB_LED_K'}.items():assert dp['U501',pin]=='/'+n
for ref,pin,n in [('D501','1','BL_LED_A'),('D501','2','BL_SW'),('R501','1','BL_FB_LED_K'),('R501','2','GND'),('R502','2','GND')]:assert dp[ref,pin]=='/'+n
bom=[]
for ref,z in dc.items():
 if ref.startswith(('J','U','D','L','R','C')):
  fields={one(y,'name')[1]:y[2] for b in z if tag(b)=='fields' for y in b[1:] if tag(y)=='field' and len(y)>2}
  bom.append(dict(reference=ref,value=ds[ref][0],MPN=fields.get('MPN','UNSELECTED'),footprint=ds[ref][1],status='REVIEW ONLY; not approved or production'))
with (H/'rev1/proposals/phase23d/display-bom.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(bom[0]));w.writeheader();w.writerows(bom)
with (H/'rev1/proposals/phase23d/display-pin-net.csv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f);w.writerow(['reference','pin','net']);w.writerows((r,pin,n) for (r,pin),n in sorted(dp.items()))
def erc(path):
 d=json.loads(path.read_text());vs=[v for s in d['sheets'] for v in s['violations']];return {k:sum(x['severity']==k for x in vs) for k in ('error','warning')}
e=erc(V/'production-erc.json');de=erc(V/'display-erc.json');fe=erc(V/'flash-erc.json');assert e=={'error':0,'warning':150} and de==fe=={'error':0,'warning':0}
source=(A/'main/main.cpp').read_text();assert not re.search(r'esp_efuse_(write|burn|batch_write)',source)
assert not any(x in source for x in ('esp_vfs','nvs_flash','esp_flash_erase_chip','esp_partition_erase_range'))
assert 'esp_flash_default_chip' in source and 'writable(a,n)' in source and 'writable(a,sector)' in source
builds=[]
for profile in ('rev3','legacy'):
 d=json.loads((V/f'build-{profile}.json').read_text());assert d['returncode']==0 and not d['flashed']
 for name,digest in d['app_source_sha256'].items():assert sha(A/name)==digest,(profile,name,'stale build')
 assert sha(A/f'build-{profile}/popcalc_flash23d.bin')==d['binary_sha256']
 builds.append(dict(profile=profile,binary_bytes=d['binary_bytes'],binary_sha256=d['binary_sha256']))
assert 'PASS:' in (V/'host-policy.log').read_text()
assert json.loads((V/'native-audit.json').read_text())['result']=='PASS'
calc=dict(sense_R_ohm=2.61,I_nom_mA=.2/2.61*1000,I_min_mA=.196/(2.61*1.01)*1000,I_max_mA=.204/(2.61*.99)*1000,not_panel_maximum_current_qualification=True)
out=dict(result='PASS',preserved_baseline_files=len(base),production_components=len(c),production_pin_memberships=len(p),production_connectivity_identical=True,production_ERC=e,flash_review_ERC=fe,display_review_ERC=de,display_candidate_parts=len(bom),display_unassigned_candidate_lands=sum(not x['footprint'] for x in bom),display_pin_and_boost_topology_verified=True,builds=builds,host_policy_test='PASS; not hardware',backlight_calculation=calc,physical_tests_run=False,flashed=False,production_flash_integrated=False,PCB_sha256=sha(H/'popcalc.kicad_pcb'))
(V/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
