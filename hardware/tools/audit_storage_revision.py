"""Read-only production acceptance checks; writes evidence, never CAD."""
from pathlib import Path
import collections, csv, hashlib, json
import sexpdata as s
R=Path(__file__).resolve().parents[2];H=R/'hardware';V=H/'validation/storage-revision'
REMOVED={'J5','C22','C23','U7','U8','U9',*('R'+str(i) for i in range(46,52))}
PADS={'67','68','69','70','71','72','81'}
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def net(path):
    d=s.loads(path.read_text(encoding='utf8'))
    return {one(c,'ref')[1]:c for c in one(d,'components')[1:]}, {
        (one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1]
        for n in one(d,'nets')[1:] for z in n if tag(z)=='node'}

b,bp=net(V/'before.net');a,ap=net(V/'after.net')
assert set(b)-set(a)==REMOVED and not set(a)-set(b)
freed={('U1',pin) for pin in PADS}
assert set(bp)-set(ap)=={n for n in bp if n[0] in REMOVED}
assert len(bp)-len(ap)==44
for node,netname in ap.items():
    if node in freed:assert netname.startswith('unconnected-'),(node,netname)
    else:assert bp[node]==netname,(node,bp[node],netname)
assert len(ap)-len(freed)==503
# No retained component property, field, pin definition or UUID changed.
for ref,comp in a.items():assert comp==b[ref],ref
assert not any(n.lstrip('/') in {'SD_D0','SD_D1','SD_D2','SD_D3','SD_CLK','SD_CMD','EXP_GPIO'} for n in ap.values())
idx=json.loads((H/'rev1/connectivity.json').read_text())
assert set(idx)==set(a)
for ref in idx:assert idx[ref]['pins']=={pin:n for (r,pin),n in ap.items() if r==ref}
for name in ['rev1/bom.csv','docs/prototype-bom.csv','rev1/reference-reconciliation.csv']:
    rows=list(csv.DictReader((H/name).open(encoding='utf8')))
    refs={x['reference'] for x in rows}
    if name.endswith('reference-reconciliation.csv'):
        assert len(rows)==len(a)==188 and refs==set(a),name
    else:
        # Existing off-board pack/panel/camera/antenna procurement rows are not
        # schematic symbols. Preserve them exactly, rather than deleting them
        # merely to make the BOM row count equal the reference count.
        old=list(csv.DictReader((V/'before/hardware'/name).open(encoding='utf8')))
        extras={x['reference']:x for x in old if x['reference'] not in b}
        assert refs==set(a)|set(extras) and len(rows)==188+len(extras),name
        assert {x['reference']:x for x in rows if x['reference'] in extras}==extras,name
    if 'nets' in rows[0]:
        for row in rows:assert set(row['nets'].split(';'))==set(idx[row['reference']]['pins'].values())
erc={}
for stage in ['before','after','expanded-before','expanded-after']:
    d=json.loads((V/('erc-'+stage+'.json')).read_text())
    items=[i for sh in d['sheets'] for i in sh['violations']]
    assert all(i['severity']=='warning' for i in items)
    erc[stage]=dict(collections.Counter(i['type'] for i in items))
assert erc['before']==erc['after']=={'isolated_pin_label':150}
assert erc['expanded-before']==erc['expanded-after']=={'isolated_pin_label':150,'footprint_filter':6}
review,rp=net(V/'spi-review.net')
rp={node:name.lstrip('/') for node,name in rp.items()}
expected={'1':'DATA_CS_N','2':'DATA_DO','3':'DATA_WP_N','4':'GND','5':'DATA_DI','6':'DATA_CLK','7':'DATA_HOLD_N','8':'+3V3','9':'GND'}
for pin,n in expected.items():assert rp['U401',pin]==n,(pin,rp['U401',pin],n)
for ref,n1,n2 in [('R401','+3V3','DATA_CS_N'),('R402','+3V3','DATA_WP_N'),('R403','+3V3','DATA_HOLD_N'),
                  ('R404','HOST_CLK','DATA_CLK'),('R405','HOST_MOSI','DATA_DI'),('R406','DATA_DO','HOST_MISO'),
                  ('C401','+3V3','GND'),('C402','+3V3','GND')]:
    assert rp[ref,'1']==n1 and rp[ref,'2']==n2,ref
d=json.loads((V/'spi-review-erc.json').read_text());assert not any(sh['violations'] for sh in d['sheets'])
board=H/'popcalc.kicad_pcb';baseline=json.loads((V/'before-hashes.json').read_text())
assert sha(board)==baseline['hardware\\popcalc.kicad_pcb']=='82c78095b377d123e671b42d588551228cbe5b8db62f07b7be38272959368cf9'
for rel in ['hardware\\popcalc.kicad_pro',*('hardware\\schematics\\'+x+'.kicad_sch' for x in ['power','usb','camera','display','debug','exam','keypad'])]:
    assert sha(R/rel)==baseline[rel],rel
fp=list(csv.DictReader((V/'footprint-pad-audit.csv').open(encoding='utf8')))
assert len(fp)==188
missing=[r for r,x in idx.items() if not x['footprint']]
assert set(missing)=={'J1','J2','J3','J4','JP1','SW50','SW51','SW52','SW53','D50'}
drc=json.loads((V/'drc-unchanged-pcb.json').read_text())
assert [len(drc[k]) for k in ['violations','unconnected_items','schematic_parity']]==[0,341,47]
# The earlier phase checkpoint also covers firmware, libraries and alternative
# CAD sources. All changes since it must be this explicit current-source set
# (the tracker pair had already changed during Phase22).
checkpoint=json.loads((H/'validation/phase22/source-before.json').read_text())
allowed={'hardware/'+p for p in ['popcalc.kicad_sch','README.md',
    'docs/component-selection.md','docs/gpio-allocation-phase8.csv','docs/gpio-plan.json',
    'docs/module-pin-map.csv','docs/prototype-bom.csv','rev1/bom.csv',
    'rev1/component-decisions.csv','rev1/connectivity.json','rev1/footprint-status.md',
    'rev1/README.md','rev1/reference-reconciliation.csv','schematics/processor.kicad_sch',
    'schematics/storage.kicad_sch']}
changed={name for name,h in checkpoint.items() if not (R/name).is_file() or sha(R/name)!=h}
assert changed==allowed,changed^allowed
firmware_preserved=sum(name.startswith('firmware/') for name in checkpoint)
assert firmware_preserved==485
historic=json.loads((H/'validation/phase22/manifest.json').read_text())
historic_checked=0
for row in historic['files']:
    if row['path'] in {'hardware/docs/component-selection.md','hardware/rev1/component-decisions.csv'}:continue
    assert sha(R/row['path'])==row['sha256'],row['path']
    historic_checked+=1
result=dict(status='PASS: authorised removal / unchanged PCB / isolated proposal; not electrical release',
    references_before=len(b),references_after=len(a),removed_references=sorted(REMOVED),
    removed_pin_memberships=44,freed_U1_pads=sorted(PADS),unchanged_surviving_pin_memberships=503,
    unchanged_retained_component_records=len(a),ERC=erc,review_ERC_errors=0,review_ERC_warnings=0,
    footprint_assigned=178,footprint_unassigned=missing,PCB_sha256=sha(board),
    PCB_DRC=dict(geometric=0,unconnected=341,parity=47),
    earlier_checkpoint_files_preserved=len(checkpoint)-len(changed),firmware_files_preserved=firmware_preserved,
    historical_phase22_package_files_preserved=historic_checked,
    production_flash_added=False,PCB_modified=False,charging_enabled=False,physical_testing=False)
(V/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
