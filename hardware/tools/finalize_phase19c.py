"""Check evidence freshness, refresh current indexes, and hash Phase19C outputs."""
from pathlib import Path
import collections,csv,hashlib,json,re,shutil
H=Path(__file__).resolve().parents[1];R=H.parent;V=H/'validation/phase19c'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
audit=read(V/'audit.json');assert audit['status'].startswith('PASS')
before=read(V/'before-hashes.json')
assert sha(H/'popcalc.kicad_pcb')==before['hardware/popcalc.kicad_pcb']
assert sha(H/'popcalc.kicad_pro')==before['hardware/popcalc.kicad_pro']
for mode,source in [('before',V/'before'),('final',H)]:
    snapshot=V/('expanded-'+mode)
    for p in [source/'popcalc.kicad_sch',source/'fp-lib-table',source/'sym-lib-table',
              *list((source/'schematics').glob('*.kicad_sch')),*list((source/'libraries').rglob('*'))]:
        if p.is_file():assert sha(p)==sha(snapshot/p.relative_to(source)),p
    project=read(snapshot/'popcalc.kicad_pro');expected=read(source/'popcalc.kicad_pro')
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        expected['erc']['rule_severities'][key]='warning'
    assert project==expected
parts=read(H/'rev1/connectivity.json');assert len(parts)==200
assert sum(bool(z['footprint']) for z in parts.values())==190
budget=read(V/'flash-budget.json');assert len(budget['proposals'])==3
assert not budget['firmware_configuration_modified']
for p in [R/'docs/phase19c-handover.md',*list((H/'docs').glob('phase19c-*.md'))]:
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf8')):
        if not target.startswith(('https:','http:','#')):assert (p.parent/target.split('#')[0]).exists(),(p,target)

current=H/'rev1/validation'
for source,dest in [('final.net','current.net'),('erc-final.json','erc.json'),
                    ('erc-expanded-final.json','erc-all-categories.json'),('pcb-drc.json','drc-main.json'),
                    ('netlist-audit.json','netlist-audit.json')]:shutil.copy2(V/source,current/dest)
c=read(current/'audit.json');c.update({'footprints_assigned':190,'unassigned':10,
 'source_of_current_results':'hardware/validation/phase19c/',
 'new_footprint_layout_gate':'U4 selected TI land has0.15mm Cu gap;0.20mm default produces two fixture clearance findings; no canonical rule changed'})
(current/'audit.json').write_text(json.dumps(c,indent=2)+'\n')

changes=[]
for name,old in before.items():
    p=R/name;assert p.exists(),name
    if sha(p)!=old:changes.append({'path':name,'before_sha256':old,'sha256':sha(p),'status':'modified'})
new_paths=[R/'docs/phase19c-handover.md',H/'rev1/camera-reference-pinout.csv',
 H/'libraries/footprints/popcalc.pretty/Texas_RNM0015A_TPS63070_2.5x3mm.kicad_mod',
 *list((H/'docs').glob('phase19c-*.md')),*list((H/'tools').glob('*phase19c*')),
 *list((H/'rev1/flash-proposals').glob('*'))]
for p in new_paths:
    if p.is_file() and p.relative_to(R).as_posix() not in before:
        changes.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'status':'created this phase'})
for p in [R/'README.md',H/'README.md',*list(current.glob('audit.json')),*list(current.glob('current.net')),
          *list(current.glob('erc.json')),*list(current.glob('erc-all-categories.json')),
          *list(current.glob('drc-main.json')),*list(current.glob('netlist-audit.json'))]:
    changes.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'status':'updated report/entry; no pre-edit hash in109-file hardware checkpoint'})
evidence=[{'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
          for p in sorted(V.iterdir()) if p.is_file() and p.name!='final-manifest.json']
results={'date':'2026-10-21','KiCad':'10.0.5','baseline_default_ERC':'0 errors /150 warnings',
 'final_default_ERC':'0 errors /150 warnings','baseline_expanded_ERC':'0 errors /156 warnings',
 'final_expanded_ERC':'0 errors /156 warnings','connectivity_regressions':'none;554 assignments unchanged',
 'assigned_footprints':190,'unassigned':10,'PCB_unchanged':True,
 'canonical_PCB_DRC':{'geometric':0,'unrouted':341,'parity':52},
 'new_footprint_fixture_DRC':{'clearance_violations':2,'unconnected':0,'reason':'Manufacturer0.15mm Cu gap versus0.20mm default; not suppressed'},
 'partition_proposals':'3 accepted by local ESP-IDF6.1 tool and independent binary round-trip',
 'physical_validation':False,'release':'DESIGN IN PROGRESS; manufacturing blocked',
 'modified_or_created_files':changes,'evidence':evidence}
(V/'final-manifest.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({k:v for k,v in results.items() if k not in ['modified_or_created_files','evidence']},indent=2))
