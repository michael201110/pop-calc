"""Acceptance/preservation audit for the Phase22 decision package, not electrical certification."""
from pathlib import Path
import collections,csv,hashlib,json
import sexpdata as s
R=Path(__file__).resolve().parents[2];V=R/'hardware/validation/phase22';P=R/'hardware/rev1/proposals/phase22'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
before=read(V/'source-before.json')
allowed={'hardware/docs/component-selection.md','hardware/rev1/component-decisions.csv'}
changed=[name for name,h in before.items() if not (R/name).exists() or sha(R/name)!=h]
assert set(changed)==allowed,changed
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(z for z in x if tag(z)==k)
def net(path):
    d=s.loads(path.read_text(encoding='utf8'))
    return {one(c,'ref')[1]:c for c in one(d,'components')[1:]},\
        {(one(z,'ref')[1],str(one(z,'pin')[1])):one(n,'name')[1]
         for n in one(d,'nets')[1:] for z in n if tag(z)=='node'},len(one(d,'nets'))-1
a,ap,an=net(V/'before.net');b,bp,bn=net(V/'final.net')
assert a==b and ap==bp and an==bn==164 and len(b)==200 and len(bp)==554
counts={}
for name,total in [('erc-before',150),('erc-final',150),('erc-expanded-before',156),('erc-expanded-final',156),('sd-review-erc',0)]:
    d=read(V/(name+'.json'));items=[i for sh in d['sheets'] for i in sh['violations']]
    assert len(items)==total and all(i['severity']=='warning' for i in items),name
    counts[name]=dict(collections.Counter(i['type'] for i in items))
assert counts['erc-before']==counts['erc-final']=={'isolated_pin_label':150}
assert counts['erc-expanded-before']==counts['erc-expanded-final']=={'isolated_pin_label':150,'footprint_filter':6}
drc=read(V/'drc.json');assert [len(drc[x]) for x in ['violations','unconnected_items','schematic_parity']]==[0,341,52]
fixture={}
for name,want in [('rnm-baseline',2),('rnm-local-review',0),('rnm-negative-control',2)]:
    d=read(V/(name+'-drc.json'));assert len(d['violations'])==want and len(d['unconnected_items'])==0
    fixture[name]=want
fp=list(csv.DictReader((V/'footprint-pad-audit.csv').open(encoding='utf8')))
assert len(fp)==200
missing=[ref for ref,v in b.items() if not any(tag(x)=='footprint' and x[1] for x in v)]
assert set(missing)=={'J1','J2','J3','J4','JP1','SW50','SW51','SW52','SW53','D50'}
reg=list(csv.DictReader((R/'hardware/rev1/component-decisions.csv').open(encoding='utf8')))
assert len(reg)==14 and all(row['designer_approval_required'].startswith('YES') for row in reg)
for row in reg:
    for k in ['current_part','recommended_solution','alternative_solution','verified_price_or_budget',
              'electrical_compatibility','mechanical_requirements','main_engineering_risk','source_urls','exact_decision']:assert row[k]
assert set(row['reference'] for row in csv.DictReader((P/'footprint-candidates.csv').open()))==set(missing)
assert (P/'decision-table.md').read_text(encoding='utf8') in (R/'docs/phase22-handover.md').read_text(encoding='utf8')
native=read(V/'native-candidates.json');assert native['copper_layers']==2 and native['tracks_vias']==native['zones']==0
c=read(V/'calculations.json');assert c['partition_validation'].startswith('PASS')
assert c['proposal_new_pin_checks']==72 and c['state_rows']==1008 and c['uncertified_transition_rows']==352
assert c['all_state_isolation_proven'] is False
result=dict(status='PASS for decision/proposal package; SD transient closure PARTIAL, production electrical closure BLOCKED',
            initial_final_ERC=counts,live_references=200,live_nets=164,unchanged_pin_net_memberships=554,
            unassigned=sorted(missing),assigned_native_pad_coverage=190,
            PCB_sha256=sha(R/'hardware/popcalc.kicad_pcb'),PCB_DRC=dict(geometric=0,unconnected=341,parity=52),
            existing_files_checkpointed=len(before),only_existing_files_modified=changed,
            production_schematic_or_library_changes=[],production_PCB_changes=False,
            production_rules_changed=False,charging_enabled=False,physical_testing=False,
            RNM_fixture_clearance_findings=fixture,calculation_and_state_results=c,
            current_decision_rows=len(reg))
(V/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
paths=[R/'docs/phase22-handover.md',R/'hardware/docs/component-selection.md',R/'hardware/rev1/component-decisions.csv',
       *list((R/'hardware/tools').glob('*phase22*')),*list(P.glob('*')),*list(V.rglob('*'))]
manifest=[]
for p in sorted(set(paths)):
    if p.is_file() and p.name!='manifest.json':manifest.append(dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
(V/'manifest.json').write_text(json.dumps(dict(date='2026-10-21',files=manifest),indent=2)+'\n')
print(result['status']);print('Preserved',len(before)-len(changed),'existing files; only2 register views changed.')
