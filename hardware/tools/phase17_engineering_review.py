"""Source-derived multiboard, endpoint and firmware consistency review (no CAD mutation)."""

from retired_split_design import require_split_design
require_split_design()
from pathlib import Path
import collections
import csv
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[2];HW=ROOT/'hardware';V=HW/'rev1/phase17'
C=json.loads((HW/'rev1/connectivity.json').read_text())
contract=json.loads((HW/'rev1/board-contract.json').read_text())
placed={item['reference']:board for board,data in contract['boards'].items() for item in data['placements']}
assert len(placed)==sum(b['footprints'] for b in contract['boards'].values())
old_rows={row['reference']:row for row in csv.DictReader((HW/'rev1/reference-reconciliation.csv').open())}
def write_csv(name,rows):
    with (V/name).open('w',newline='',encoding='utf8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
rows=[]
for ref,data in C.items():
    destination=old_rows[ref]['intended_board']
    status='placed engineering candidate' if ref in placed else 'provisional component: part/land unverified' if not data['footprint'] else 'genuine missing placement: qualified package, subsystem/height not frozen'
    blocker='' if ref in placed else 'component selection / land / mounted height' if not data['footprint'] else 'associated power/interface endpoint placement and circuit review'
    if ref=='JP3':blocker='Vertical header mounted height not qualified against 4.2 mm rear allowance; qualify a low-profile selector before placement'
    rows.append({'reference':ref,'value':data['value'],'destination':destination,'present_board':placed.get(ref,''),
        'category':status,'physical_type':'PCB test feature' if ref.startswith('TP') else 'physical component',
        'footprint':data['footprint'],'blocker':blocker,'qualification':'Assigned land does not approve exact MPN/procurement/height'})
write_csv('reference-allocation.csv',rows)
write_csv('unplaced.csv',[row for row in rows if row['reference'] not in placed])
net_nodes=collections.defaultdict(list)
for ref,data in C.items():
    for pin,net in data['pins'].items():net_nodes[net].append((ref,pin))
coverage=[]
for net,nodes in sorted(net_nodes.items()):
    absent=sorted({r for r,pin in nodes if r not in placed});boards=sorted({old_rows[r]['intended_board'] for r,pin in nodes})
    present_boards=sorted({placed[r] for r,pin in nodes if r in placed})
    status=[]
    if net.startswith('unconnected-'):status.append('intentional NC')
    else:
        if absent:status.append('required component absent')
        if len(boards)>1:status.append('inter-board harness/endpoints not qualified')
        if len(nodes)==1:status.append('single schematic terminal: endpoint not represented')
        if not status:status.append('local routing: consult per-board native DRC')
    coverage.append({'net':net,'nodes':';'.join(f'{r}.{pin}' for r,pin in nodes),
        'intended_boards':';'.join(boards),'populated_boards':';'.join(present_boards),
        'absent_references':';'.join(absent),'status':'; '.join(status)})
write_csv('routing-coverage.csv',coverage)
header=ROOT/'firmware/components/board/include/pc/board.hpp';text=header.read_text()
mapping=list(csv.DictReader((HW/'docs/module-pin-map.csv').open()))
by_gpio={int(row['manufacturer_name'][4:]):row for row in mapping if re.fullmatch(r'GPIO\d+',row['manufacturer_name'])}
plan=[]
for field,prefix in [('rows','KEY_ROW'),('columns','KEY_COL')]:
    pins=[int(x) for x in re.search(r'\b'+field+r'\{([^}]+)\}',text)[1].split(',')]
    assert len(pins)==7
    plan.extend((f'{field}[{i}]',gpio,f'{prefix}{i}') for i,gpio in enumerate(pins))
for field,net in [('camera_enable','CAM_PWR_EN'),('display_enable','LCD_PWR_EN'),('lcd_reset','LCD_RESET_N'),
                  ('backlight_pwm','LCD_BL_PWM'),('charger_en1','USB_EN1'),('charger_en2','USB_EN2'),('battery_sense','BAT_SENSE')]:
    plan.append((field,int(re.search(r'\b'+field+r'\s*=\s*(\d+)',text)[1]),net))
gpio_rows=[]
for field,gpio,net in plan:
    row=by_gpio[gpio];pad=row['module_pad']
    assert row['net_or_external_NC']==net and C['U1']['pins'][pad]=='/'+net,(field,gpio,pad)
    gpio_rows.append({'firmware_field':field,'gpio':gpio,'module_pad':pad,'schematic_net':'/'+net,'mapping_matches':True,
        'qualification':'GPIO39-48 voltage-domain configuration still blocked' if 39<=gpio<=48 else 'Pin map only; physical execution not verified'})
assert len({x[1] for x in plan})==len(plan)
assert 'matrix_qualified = false' in text and 'peripherals_qualified = false' in text
write_csv('firmware-gpio-audit.csv',gpio_rows)
sources=json.loads((ROOT/'firmware/validation/idf-rev3.json').read_text())['source_sha256']
assert all(hashlib.sha256((ROOT/'firmware'/name).read_bytes()).hexdigest()==expected for name,expected in sources.items())
erc={}
for name in ('erc','erc-all-categories'):
    data=json.loads((HW/f'rev1/validation/{name}.json').read_text())
    findings=[v for sheet in data['sheets'] for v in sheet.get('violations',[])]
    erc[name]=dict(collections.Counter(v['severity'] for v in findings));erc[name]['ignored_categories']=len(data['ignored_checks'])
    assert not erc[name].get('error',0)
    if name=='erc-all-categories':assert not data['ignored_checks']
# The diagnostic project's schematic copies must match the actual canonical set.
diagnostic=HW/'rev1/validation/erc-all-categories-project'
for path in [HW/'popcalc.kicad_sch',*(HW/'schematics').glob('*.kicad_sch')]:
    assert path.read_bytes()==(diagnostic/path.relative_to(HW)).read_bytes(),path
result={'references':len(C),'placed':len(placed),'globally_unplaced':len(C)-len(placed),
    'destinations':dict(collections.Counter(row['destination'] for row in rows)),
    'all_references_accounted':True,'nonphysical_objects_in_component_netlist':0,
    'footprints_assigned':sum(bool(d['footprint']) for d in C.values()),
    'unassigned_references':[r for r,d in C.items() if not d['footprint']],
    'schematic_nets':len(coverage),'inter_board_nets':sum('inter-board' in r['status'] for r in coverage),
    'single_terminal_non_NC_nets':[r['net'] for r in coverage if 'single schematic terminal' in r['status']],
    'gpio_mappings_checked':len(gpio_rows),'firmware_source_hashes_unchanged':len(sources),'ERC':erc,
    'caveat':'No selected inter-board connector or display/camera/storage endpoint was invented. Zero local DRC gaps is not complete system connectivity.'}
(V/'engineering-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
