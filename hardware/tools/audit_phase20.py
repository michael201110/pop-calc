"""Acceptance for the Phase20 annotated schematic and review artifacts."""
from pathlib import Path
import collections,csv,hashlib,json,re
import sexpdata as s
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase20';P=H/'rev1/proposals/phase20'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tag=lambda z:str(z[0]) if isinstance(z,list) and z else ''
one=lambda z,k:next(t for t in z if tag(t)==k)
allowed={'hardware/schematics/power.kicad_sch','hardware/schematics/storage.kicad_sch',
         'hardware/schematics/debug.kicad_sch','hardware/docs/component-selection.md','hardware/rev1/component-decisions.csv'}
changes=[]
for name,old in read(V/'before-hashes.json').items():
    p=R/name;assert p.exists(),name
    if sha(p)!=old:assert name in allowed,name;changes.append(name)
assert set(changes)==allowed,changes
note_changes={}
for rel,count in [('power',4),('storage',1),('debug',1)]:
    a=s.loads((V/f'before/schematics/{rel}.kicad_sch').read_text(encoding='utf8'))
    b=s.loads((H/f'schematics/{rel}.kicad_sch').read_text(encoding='utf8'))
    old=[t[1] for t in a if tag(t)=='text'];new=[t[1] for t in b if tag(t)=='text']
    assert len(old)==len(new) and sum(x!=y for x,y in zip(old,new))==count
    for d in [a,b]:
        for t in d:
            if tag(t)=='text':t[1]='TEXT REDACTED FOR STRUCTURAL COMPARISON'
    assert a==b,rel # Includes every wire, label, junction, symbol, NC, UUID and position.
    note_changes[rel]=count
def net(path):
    d=s.loads(path.read_text(encoding='utf8'));nodes={}
    for n in one(d,'nets')[1:]:
        for z in n:
            if tag(z)=='node':
                k=(one(z,'ref')[1],str(one(z,'pin')[1]));assert k not in nodes;nodes[k]=one(n,'name')[1]
    return nodes,{one(c,'ref')[1]:c for c in one(d,'components')[1:]},len(one(d,'nets'))-1
old,oc,on=net(V/'before.net');nodes,comps,nn=net(V/'final.net')
assert old==nodes and len(nodes)==554 and on==nn==164 and oc==comps and len(comps)==200
index=read(H/'rev1/connectivity.json')
for r,c in comps.items():
    assert one(c,'value')[1]==index[r]['value']
    assert next((z[1] for z in c if tag(z)=='footprint'),'')==index[r]['footprint']
    assert {pin:n for (ref,pin),n in nodes.items() if ref==r}==index[r]['pins']
same=lambda *keys:len({nodes[k] for k in keys})==1
assert same(('U2','4'),('R3','2'),('JP1','1')) and nodes['JP1','1']!=nodes['JP1','2']
assert same(('R3','1'),('U2','10')) and same(('JP1','2'),('U2','8'))
assert nodes['U1','66'].startswith('unconnected-') and nodes['U1','76'].startswith('unconnected-')
assert {k for k,n in nodes.items() if n==nodes['U4','2']}=={('U4','2'),('R35','2'),('TP6','1')}
counts={}
for name,n in [('erc-before',150),('erc-final',150),('erc-expanded-before',156),('erc-expanded-final',156)]:
    d=read(V/(name+'.json'));items=[x for sh in d['sheets'] for x in sh['violations']]
    assert len(items)==n and all(x['severity']=='warning' for x in items)
    counts[name]=dict(collections.Counter(x['type'] for x in items))
assert counts['erc-before']==counts['erc-final']=={'isolated_pin_label':150}
assert counts['erc-expanded-before']==counts['erc-expanded-final']=={'isolated_pin_label':150,'footprint_filter':6}
for label,source in [('before',V/'before'),('final',H)]:
    snap=V/('expanded-'+label)
    for p in [source/'popcalc.kicad_sch',source/'fp-lib-table',source/'sym-lib-table',
              *list((source/'schematics').glob('*.kicad_sch')),*list((source/'libraries').rglob('*'))]:
        if p.is_file():assert sha(p)==sha(snap/p.relative_to(source)),p
    d=read(source/'popcalc.kicad_pro')
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:d['erc']['rule_severities'][key]='warning'
    assert d==read(snap/'popcalc.kicad_pro')
with (V/'footprint-pad-audit.csv').open(newline='') as f:fp=list(csv.DictReader(f))
assert sum(z['load_status'].startswith('LOADED') for z in fp)==190
missing={z['reference'] for z in fp if z['load_status']=='UNASSIGNED'}
assert missing=={'J1','J2','J3','J4','JP1','SW50','SW51','SW52','SW53','D50'}
with (P/'unassigned-part-requirements.csv').open(encoding='utf8',newline='') as f:reqs=list(csv.DictReader(f))
assert {z['reference'] for z in reqs}==missing and len(reqs)==10
for z in reqs:assert json.loads(z['exact_live_pin_nets'])==index[z['reference']]['pins']
with (P/'display-integration-plan.csv').open(encoding='utf8',newline='') as f:display=list(csv.DictReader(f))
assert {int(z['manufacturer_reference_contact']) for z in display}==set(range(1,21))
for z in display:
    assert z['live_connection_added']=='NO'
    if z['module_pad'].isdigit():assert nodes['U1',z['module_pad']]=='/'+z['existing_module_reservation']
camera=read(P/'camera-host-contract.json');assert len(camera['reservations'])==12
for z in camera['reservations']:assert nodes['U1',z['module_pad']]=='/'+z['existing_net']
assert all(not z['selected_Seeed_contact_verified'] for z in camera['reference_crosswalk_not_selected_head'])
state=read(V/'sd-live-state-gates.json');assert len(state['states'])==9 and state['overall'].startswith('BLOCKED')
for r in state['live_pull_refs']:assert nodes[r,'1']==nodes['J5','P4']=='+3V3'
assert next(z for z in state['states'] if z['state']=='card-removed')['current_external_pull_exceeds_host_rail']
model=read(V/'journal-tests.json');assert model['status']=='PASS' and not model['production_backend_implemented']
assert model['power_cut_operation_prefixes']==2091 and model['torn_operation_cases']==129
part=read(V/'partition-validation.json');assert part['status']=='PASS' and not part['firmware_configuration_modified']
assert part['source_sha256']==sha(H/'rev1/proposals/phase19d/16mb-session-journal.csv')
assert next(x for x in part['partitions'] if x['name']=='session_data')['bytes']==model['partition_bytes']
calc=read(V/'electrical-calculations.json');assert abs(calc['ADC_resistor_only_max_V']['4.2']-2.121)<1e-9
assert 3.505<calc['regulator_pfm_divider_bias_corner_V'][1]<3.506
pcb=read(V/'pcb-drc.json');assert not pcb['violations'] and len(pcb['unconnected_items'])==341 and len(pcb['schematic_parity'])==52
for p in [R/'docs/phase20-handover.md',H/'docs/component-selection.md']:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not link.startswith(('https:','http:','#')):assert (p.parent/link.split('#')[0]).exists(),(p,link)
result=dict(status='PASS for documented partial scope; electrical closure BLOCKED',date='2026-10-21',KiCad='10.0.5',
    live_annotation_blocks_changed=note_changes,live_electrical_objects_changed=0,unchanged_pin_net_assignments=554,
    components=200,nets=164,ERC=counts,native_pin_coverage=190,unassigned=sorted(missing),
    PCB_byte_identical=True,PCB_sha256=sha(H/'popcalc.kicad_pcb'),live_rules_unchanged=True,
    PCB_DRC=dict(geometric=0,unrouted=341,parity=52),host_journal=model,
    camera_selected_pinout_verified=False,display_contacts_planned=20,SD_states=9,
    partition_tool_validation='PASS; proposal only',charging_enabled=False,physical_tests=False,readiness='DESIGN IN PROGRESS',
    checkpointed_changes=changes)
(V/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
