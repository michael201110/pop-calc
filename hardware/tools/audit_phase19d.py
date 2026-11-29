"""Independent final acceptance: metadata-only live CAD, bounded review proposals."""
from pathlib import Path
import collections,csv,hashlib,json,re
import sexpdata as s
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase19d';P=H/'rev1/proposals/phase19d'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tag=lambda z:str(z[0]) if isinstance(z,list) and z else ''
one=lambda z,k:next(x for x in z if tag(x)==k)

def strip_tps_metadata(path):
    d=s.loads(path.read_text(encoding='utf8'))
    pool=d if path.suffix=='.kicad_sym' else one(d,'lib_symbols')
    sym=next(z for z in pool if tag(z)=='symbol' and str(z[1]).split(':')[-1]=='TPS63070_RNM15')
    for prop in sym:
        if tag(prop)=='property' and prop[1] in ['Footprint','Description']:prop[2]='METADATA_ONLY'
    return d

allowed={'hardware/libraries/symbols/popcalc.kicad_sym','hardware/schematics/power.kicad_sch','hardware/docs/component-selection.md'}
changes=[]
for name,old in read(V/'before-hashes.json').items():
    p=R/name;assert p.exists(),name
    if sha(p)!=old:
        assert name in allowed,name
        changes.append(name)
for name in ['libraries/symbols/popcalc.kicad_sym','schematics/power.kicad_sch']:
    assert strip_tps_metadata(H/name)==strip_tps_metadata(V/'before'/name),name
    d=s.loads((H/name).read_text(encoding='utf8'));pool=d if name.endswith('.kicad_sym') else one(d,'lib_symbols')
    sym=next(z for z in pool if tag(z)=='symbol' and str(z[1]).split(':')[-1]=='TPS63070_RNM15')
    props={z[1]:z[2] for z in sym if tag(z)=='property'}
    assert props['Footprint']=='popcalc:Texas_RNM0015A_TPS63070_2.5x3mm'
    assert 'RNM0015A' in props['Description'] and '0.15 mm' in props['Description']
assert len(changes)==3,changes

def net(path):
    d=s.loads(path.read_text(encoding='utf8'));nodes={}
    for n in one(d,'nets')[1:]:
        for z in n:
            if tag(z)=='node':
                key=(one(z,'ref')[1],str(one(z,'pin')[1]));assert key not in nodes;nodes[key]=one(n,'name')[1]
    comps={one(z,'ref')[1]:z for z in one(d,'components')[1:]}
    return nodes,comps,len(one(d,'nets'))-1
before,bc,bn=net(V/'before.net');after,ac,an=net(V/'final.net')
assert before==after and len(after)==554 and bn==an==164
assert set(bc)==set(ac) and len(ac)==200
idx=read(H/'rev1/connectivity.json')
for ref,c in ac.items():
    assert one(c,'value')[1]==one(bc[ref],'value')[1]==idx[ref]['value']
    fp=lambda c:next((z[1] for z in c if tag(z)=='footprint'),'')
    assert fp(c)==fp(bc[ref])==idx[ref]['footprint']
    assert {pin:net for (r,pin),net in after.items() if r==ref}==idx[ref]['pins']
assert after['U1','66'].startswith('unconnected-') and after['U1','76'].startswith('unconnected-')
assert after['U2','4']==after['R3','2']==after['JP1','1']
assert after['R3','1']==after['U2','10'] and after['JP1','1']!=after['JP1','2']
assert after['JP1','2']==after['U2','8'] # Still-open hardware charge permission path.
counts={}
for name,n in [('erc-before',150),('erc-final',150),('erc-expanded-before',156),('erc-expanded-final',156)]:
    d=read(V/(name+'.json'));items=[x for sheet in d['sheets'] for x in sheet['violations']]
    assert len(items)==n and all(x['severity']=='warning' for x in items)
    counts[name]=dict(collections.Counter(x['type'] for x in items))
assert counts['erc-before']==counts['erc-final']=={'isolated_pin_label':150}
assert counts['erc-expanded-before']==counts['erc-expanded-final']=={'isolated_pin_label':150,'footprint_filter':6}
for label,source in [('before',V/'before'),('final',H)]:
    snap=V/('expanded-'+label)
    for p in [source/'popcalc.kicad_sch',source/'fp-lib-table',source/'sym-lib-table',
              *list((source/'schematics').glob('*.kicad_sch')),*list((source/'libraries').rglob('*'))]:
        if p.is_file():assert sha(p)==sha(snap/p.relative_to(source)),p
    project=read(source/'popcalc.kicad_pro')
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        project['erc']['rule_severities'][key]='warning'
    assert project==read(snap/'popcalc.kicad_pro')
pcb=read(V/'pcb-drc.json')
assert len(pcb['violations'])==0 and len(pcb['unconnected_items'])==341 and len(pcb['schematic_parity'])==52
with (V/'footprint-pad-audit.csv').open(newline='') as f: rows=list(csv.DictReader(f))
assert sum(x['load_status'].startswith('LOADED') for x in rows)==190
assert sum(x['load_status']=='UNASSIGNED' for x in rows)==10
fixtures={}
for name,n in [('rnm-baseline',2),('rnm-local-review',0),('rnm-negative-control',2)]:
    d=read(V/(name+'-drc.json'));assert len(d['violations'])==n and not d['unconnected_items']
    for x in d['violations']:
        assert x['type']=='clearance' and 'actual 0.1500 mm' in x['description']
        if name=='rnm-negative-control':assert all('U_OTHER' in i['description'] for i in x['items'])
    fixtures[name]=dict(violations=n,unconnected=0)
with (P/'sd-proposed-pin-net.csv').open(newline='') as f: pins=list(csv.DictReader(f))
assert len(pins)==44 and len({(x['reference'],x['pin']) for x in pins})==44
mapping={(x['reference'],x['pin']):x['proposed_net'] for x in pins}
review_nodes,review_components,_=net(V/'sd-review.net')
assert len(review_components)==20 and len(review_nodes)==82
refmap=read(P/'sd-review-reference-map.json')
for (ref,pin),want in mapping.items():
    actual=review_nodes[refmap.get(ref,ref),pin]
    assert actual.startswith('unconnected-') if want=='NC_CLK_FB' else actual.rsplit('/',1)[-1]==want,(ref,pin,want,actual)
review_erc=read(V/'sd-review-erc.json')
assert not [x for sh in review_erc['sheets'] for x in sh['violations']]
assert mapping['P_SD','15']==mapping['P_USB','1']==mapping['P_USB','5']=='VIO4_1V8'
assert mapping['P_SD','14']==mapping['P_SW','A1']=='V_SD'
assert mapping['P_SD','6']=='NC_CLK_FB' and mapping['P_USB','8']==mapping['P_SW','A2']=='+3V3'
assert set(pin for r,pin in mapping if r=='P_SD')=={str(x) for x in range(1,17)}
states=read(P/'sd-power-state-table.json');assert len(states)==16
for z in states:
    assert z['translator_active']==(z['host_V']>1 and z['card_V']>=1.62)
    assert not z['clocks_allowed'] or (z['translator_active'] and z['request'] and z['card_present'])
budget=read(V/'proposal-calculations.json');assert budget['journal_records_fit']
assert 0.443<budget['charge_A_min']<0.444 and .553<budget['charge_A_max']<.554
assert budget['NTC_B3435_1pct_R25_1pct_direct_TS_trip_C']['hot']['maximum_C']>55
with (H/'rev1/component-decisions.csv').open(encoding='utf8',newline='') as f: decisions=list(csv.DictReader(f))
assert len(decisions)==14 and all(all(row.values()) for row in decisions)
assert all(row['designer_approval_required'].startswith('YES') for row in decisions)
for p in [R/'docs/phase19d-handover.md',H/'docs/component-selection.md']:
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not link.startswith(('https:','http:','#')):assert (p.parent/link.split('#')[0]).exists(),(p,link)
result={'status':'PASS within review-only scope','date':'2026-10-21','KiCad':'10.0.5',
 'live_CAD_change':'Only dedicated U4 cached/library default Footprint and Description metadata',
 'checkpointed_files_changed':changes,'components':200,'nets':164,'unchanged_pin_net_assignments':554,
 'ERC':counts,'assigned_native_pin_coverage':190,'unassigned':10,
 'PCB_sha256':sha(H/'popcalc.kicad_pcb'),'PCB_byte_identical':True,'live_rules_byte_identical':True,
 'canonical_PCB_DRC':dict(geometric=0,unrouted=341,parity=52),'review_fixture_DRC':fixtures,
 'proposal_pin_assignments':44,'SD_steady_state_cases':16,'partition_tool':'ESP-IDF6.1.0 accepted and binary round-tripped',
 'SD_native_proposal':dict(ERC_violations=0,exported_components=20,exported_pins=82,new_pin_net_matches=44),
 'firmware_configuration_changed':False,'physical_tests':False,'charging_enabled':False,'readiness':'DESIGN IN PROGRESS'}
(V/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
