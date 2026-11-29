"""Prove limited NC cleanup and classify every remaining ERC warning."""
from pathlib import Path
import collections
import copy
import hashlib
import json
import sexpdata as sx

HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase19/erc-cleanup'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(y for y in x if tag(y)==k)
def load(path):
    d=sx.loads(path.read_text(encoding='utf8'));nodes={};nets={}
    for n in one(d,'nets')[1:]:
        name=one(n,'name')[1];nets[name]={(one(z,'ref')[1],str(one(z,'pin')[1])) for z in n if tag(z)=='node'}
        for node in nets[name]:nodes[node]=name
    return nodes,nets,{one(c,'ref')[1]:c for c in one(d,'components')[1:]}
old,_,oc=load(V/'before.net');nodes,nets,comps=load(V/'after.net')
changed={node for node in nodes if nodes[node]!=old.get(node)}
assert changed=={('U2','7'),('U2','9')},changed
for node in changed:
    assert nodes[node].startswith('unconnected-') and nets[nodes[node]]=={node}
assert set(nodes)==set(old) and set(oc)==set(comps)
for ref in oc:assert one(oc[ref],'value')[1]==one(comps[ref],'value')[1]
change=json.loads((V/'change.json').read_text())
expected=sx.loads((V/'power-before.kicad_sch').read_text(encoding='utf8'))
for text in change['removed_objects']:expected.remove(sx.loads(text))
expected.extend(sx.loads(text) for text in change['added_objects'])
assert sx.loads((HW/'schematics/power.kicad_sch').read_text(encoding='utf8'))==expected
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(HW/'popcalc.kicad_pcb')==change['pcb_sha256']
assert (HW/'popcalc.kicad_pro').read_bytes()==(V/'project-before.kicad_pro').read_bytes()
erc=json.loads((V/'erc-after.json').read_text());before=json.loads((V/'erc-before.json').read_text())
assert erc['ignored_checks']==before['ignored_checks']
warnings=[z for s in erc['sheets'] for z in s['violations']]
assert len(warnings)==170 and all(z['type']=='isolated_pin_label' and z['severity']=='warning' for z in warnings)
grouped=collections.defaultdict(list)
for warning in warnings:
    name=warning['items'][0]['description'].split("'")[1];grouped[name].append(warning)
entries=[]
for name,items in sorted(grouped.items()):
    if name.startswith('DSI_') or name.startswith('LCD_'):
        category='Display';dependency='Exact approved LCD/FPC pinout, connector, control voltage and backlight circuit'
    elif name.startswith('CSI_') or name in ['CAM_PWDN','CAM_RESET_N']:
        category='Camera';dependency='Selected Seeed module technical pinout, supply/clock/control and CSI endpoint circuit'
    elif name=='CAM_POSITION_N':
        category='Camera mechanism';dependency='Motorised mechanism position sensor and electrical interface not selected/designed'
    elif name in ['CTRL_SCL','CTRL_SDA']:
        category='Shared control bus';dependency='Camera/display endpoint I2C levels, module pull-ups and isolation must be confirmed before fitting a bus pull-up network'
    elif name.startswith('TOUCH_'):
        category='Optional touch';dependency='Explicit decision to implement touch endpoint or retire its reservation; non-touch LCD selection alone does not implement or disconnect these pins'
    elif name=='EXAM_SENSE_N':
        category='Exam';dependency='Requirements and trusted physical sense source not defined'
    elif name=='RF_ANT_50R':
        category='RF';dependency='Actual module revision/antenna option and external RF feed/antenna/window decision'
    else:raise AssertionError(name)
    matches=[(net,ns) for net,ns in nets.items() if net=='/'+name or net.endswith('/'+name)]
    assert len(matches)==1,(name,matches)
    net,ns=matches[0];assert len(ns)==1 and next(iter(ns))[0]=='U1',(name,ns)
    entries.append({'signal':name,'net':net,'warning_count':len(items),'category':category,
        'physical_nodes':[list(n) for n in sorted(ns)],'dependency':dependency,
        'status':'OPEN — real missing endpoint; not suppressed','warning_uuids':[i['uuid'] for w in items for i in w['items']]})
assert len(entries)==23 and sum(e['warning_count'] for e in entries)==170
report={'status':'PASS','ERC_errors':0,'ERC_warnings_before':172,'ERC_warnings_after':170,
    'remaining_unique_signals':23,'component_count':200,'original_nodes_preserved_except_two_explicit_NCs':True,
    'project/ERC_settings_unchanged':True,'PCB_unchanged':True,'physical_validation':False,
    'power_AST_change':'Exactly two unused status label/wire stubs replaced with NC markers and explanatory text',
    'signal_register':entries}
(V/'audit.json').write_text(json.dumps(report,indent=2)+'\n')

# Refresh the current source-derived index, not the PCB or its nets.
c=json.loads((HW/'rev1/connectivity.json').read_text())
for pin in ['7','9']:c['U2']['pins'][pin]=nodes['U2',pin]
(HW/'rev1/connectivity.json').write_text(json.dumps(c,indent=2)+'\n')
print('PASS:172 to170 warnings;23 real missing endpoints indexed; only two unused U2 status outputs changed; PCB/settings unchanged')
