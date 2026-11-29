"""Verify the saved Phase17 milestone and frozen mechanical evidence; no case generation.

Metadata SHA updates are intentionally limited to the board stack index. Writes
current evidence/inventory, never electrical/CAD geometry or a manufacturing file.
"""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import ast
import csv
import datetime
import hashlib
import json
import re
import sexpdata as sx

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'hardware';V=HW/'rev1/phase17';M=HW/'mechanical/fusion360'
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
load=lambda path:json.loads(path.read_text(encoding='utf8'))
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
audit=load(HW/'rev1/validation/audit.json');review=load(V/'engineering-review.json')
assert (audit['references'],audit['placed'],audit['globally_unplaced'],audit['pad_nets_checked'])==(188,150,38,486)
assert (audit['footprints_assigned'],audit['unassigned'],audit['key_centres_checked'])==(176,12,49)
assert review['gpio_mappings_checked']==21 and review['firmware_source_hashes_unchanged']==47
assert len(review['single_terminal_non_NC_nets'])==32
assert audit['boards']['main']['main_only_parity']==101+38
assert sum(b['unconnected_items'] for b in audit['boards'].values())==324
assert all(not b['track_segments'] and not b['vias'] and not b['copper_zones'] for b in audit['boards'].values())
for board,data in audit['boards'].items():
    drc=load(HW/f'rev1/validation/drc-{board}.json')
    assert not drc['violations'] and not drc['ignored_checks']
    assert len(drc['unconnected_items'])==data['unconnected_items']
replay=load(V/'grouped-replayed-drc.json');assert not replay['violations'] and not replay['unconnected_items'] and not replay['ignored_checks']
contract=load(HW/'rev1/board-contract.json');stack=load(HW/'rev1/stackup.json')
for board,item in contract['boards'].items():
    path=HW/item['source'];assert sha(path)==item['sha256']
    native=sx.loads(path.read_text(encoding='utf8'))
    setup=next(x for x in native if tag(x)=='setup');layers=next(x for x in setup if tag(x)=='stackup')
    thickness=sum(float(prop[1]) for layer in layers if tag(layer)=='layer' for prop in layer if tag(prop)=='thickness')
    assert abs(thickness-1.6)<1e-6 and abs(stack[board]['total_mm']-thickness)<1e-6
    rows=[]
    for layer in layers:
        if tag(layer)!='layer':continue
        kind=next(x[1] for x in layer if tag(x)=='type')
        d=next(float(x[1]) for x in layer if tag(x)=='thickness')
        rows.append([str(layer[1]),str(kind),d])
    count=sum(row[0].endswith('.Cu') for row in rows)
    assert count==({'main':4,'keyboard':2,'usb':2,'service':2}[board])
    stack[board]['layers']=rows;stack[board]['copper_layer_count']=count
    stack[board]['sha256']=sha(path)
(HW/'rev1/stackup.json').write_text(json.dumps(stack,indent=2)+'\n')
baseline=load(V/'baseline/source-hashes.json');changes=[]
for name,before in baseline.items():
    path=ROOT/name;after=sha(path)
    if after!=before:changes.append({'path':name.replace('\\','/'),'before_sha256':before,'after_sha256':after})
assert {r['path'] for r in changes}=={'hardware/popcalc.kicad_pcb','hardware/pcb/popcalc-keyboard.kicad_pcb','hardware/pcb/popcalc-usb.kicad_pcb','hardware/pcb/popcalc-service.kicad_pcb'},changes
with (V/'native-changes.csv').open('w',newline='',encoding='utf8') as stream:
    writer=csv.DictWriter(stream,fieldnames=changes[0]);writer.writeheader();writer.writerows(changes)
candidate=load(V/'candidate-review.json');packaging=load(V/'packaging-check.json')
assert sha(HW/'popcalc.kicad_pcb')==candidate['candidate_sha256']==packaging['candidate_sha256']
assert not packaging['enclosure_geometry_generated'] and not packaging['seated_collisions']
assert len(packaging['insertion_against_frozen_sleeve'])==12
assert all(not x['collisions'] for key in ('seating','camera','insertion_against_frozen_sleeve') for x in packaging[key])
for name,expected in packaging['frozen_inputs_sha256'].items():assert sha(HW/name)==expected,name
old_mechanical=load(V/'baseline/mechanical-validation.json')
assert sha(M/'build_mechanical.py')==old_mechanical['builder_sha256']
assert sha(M/'parameters.json')==old_mechanical['parameters_sha256']
assert len(old_mechanical['STEP_reopened'])==40
for item in old_mechanical['STEP_reopened']:assert sha(M/'exports'/item['file'])==item['sha256'],item['file']
electronics=load(V/'electronics-step-validation.json')
assert not electronics['enclosure_generated'] and electronics['board_contract_sha256']==sha(HW/'rev1/board-contract.json')
assert len(electronics['exports_reopened'])==8
for item in electronics['exports_reopened']:assert item['valid'] and sha(HW/item['file'])==item['sha256']
for name,item in electronics['boards'].items():assert sha(HW/f'rev1/step/{name}-board-kicad.step')==item['source_sha256']
for name,warnings in [('erc',221),('erc-all-categories',228)]:
    assert review['ERC'][name].get('warning')==warnings and not review['ERC'][name].get('error',0)
assert 'PASS 1081 assertions' in (V/'firmware-native.log').read_text(encoding='utf8')
assert load(HW/'rev1/validation/netlist-audit.json')['status']=='PASS'
ast.parse((M/'PopcalcFusion/PopcalcFusion.py').read_text())
assert not (M/'native/popcalc_rev1.f3d').exists(),'Unexpected native file: validate actual Fusion execution before claiming status'
docs=[ROOT/'docs/phases17-18-handover.md',HW/'docs/phase17-board-architecture.md',HW/'docs/phase17-summary.md',HW/'docs/phase18-summary.md',HW/'docs/phase17-layer-review.md',M/'README.md',HW/'rev1/README.md']
missing=[]
for path in docs:
    for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf8')):
        if '://' not in target and not (path.parent/target.split('#')[0]).exists():missing.append((str(path),target))
assert not missing,missing
paths=[ROOT/'README.md',HW/'README.md',HW/'docs/design-decisions.md',*docs,M/'PopcalcFusion/PopcalcFusion.py',
       HW/'popcalc.kicad_pcb',*[p for p in (HW/'tools').glob('*.py') if 'phase17' in p.name or p.name in ('replay_main_support_routing.py','replay_main_grouped_routing.py','leave_boards_unrouted.py','validate_rev1.py')],
       *[HW/'rev1'/name for name in ('README.md','architecture-routing.md','footprint-status.md','stackup.json','board-contract.json','reference-reconciliation.csv','unassigned-footprints.csv','footprint-pad-audit.csv')],
       *[p for p in (HW/'rev1/step').glob('*.step')],
       *[p for p in V.rglob('*') if p.is_file() and 'baseline' not in p.relative_to(V).parts and p.name not in ('file-inventory.json','final-manifest.json')]]
inventory=[{'path':str(path.relative_to(ROOT)).replace('\\','/'),'bytes':path.stat().st_size,'sha256':sha(path)} for path in sorted(set(paths))]
(V/'file-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'validation':'PASS: user-requested PLACEMENT ONLY handoff; no routed copper or fills; NOT manufacturing release',
        'phase17':'DESIGN IN PROGRESS','phase18':'NATIVE CONSTRUCTION BLOCKED: Fusion opened, authentication required',
        'native_electrical_changes':changes,'references_placed':150,'globally_absent':38,'unassigned_lands':12,
        'layer_policy':'Prefer 2; at most 4','canonical_layers':{'main':4,'keyboard':2,'usb':2,'service':2},
        'routing_checkpoint':'hardware/rev1/phase17/routed-checkpoint','routing_intentionally_removed':True,
        'local_DRC_gaps':{'main':89,'keyboard':231,'usb':4,'service':0},'pad_nets_checked':486,
        'ERC':review['ERC'],'gpio_checks':21,'new_electronics_envelopes_checked':34,
        'native_board_STEP_imports':4,'device_coordinate_STEP_reopens':8,'frozen_mechanical_STEP_hashes_unchanged':40,
        'external_enclosure_builders_changed':False,'external_enclosure_modelling_executed':False,
        'fusion_script_check':'Python syntax only; NOT executed in Fusion','native_f3d_created':False,
        'existing_native_executable_assertions':1081,'firmware_rebuilt':False,'idf_rebuilt':False,
        'physical_validation':False,'manufacturing_release':False,'charging_enabled':False,'inventory_files':len(inventory)}
(V/'final-manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
