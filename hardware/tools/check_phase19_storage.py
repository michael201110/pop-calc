"""Independent exported-netlist acceptance checks for the microSD schematic edit."""
from pathlib import Path
import collections
import copy
import hashlib
import json
import sexpdata as sx

HW=Path(__file__).resolve().parents[1];V=HW/'validation/phase19/schematic-closure'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(v for v in x if tag(v)==k)
def load(path):
    d=sx.loads(path.read_text(encoding='utf8'));nodes={};nets={}
    for n in one(d,'nets')[1:]:
        name=one(n,'name')[1];nets[name]={(one(z,'ref')[1],str(one(z,'pin')[1])) for z in n if tag(z)=='node'}
        for node in nets[name]:assert node not in nodes;nodes[node]=name
    return nodes,{one(c,'ref')[1]:c for c in one(d,'components')[1:]},nets
old,oc,_=load(V/'before.net');nodes,components,nets=load(V/'after.net')
expected_old=copy.deepcopy(old)
cleanup=HW/'validation/phase19/erc-cleanup/change.json'
power_nc_reviewed=False
if cleanup.exists():
    change=json.loads(cleanup.read_text())
    for pin in ['7','9']:
        node=('U2',pin)
        assert nodes[node].startswith('unconnected-') and nets[nodes[node]]=={node}
        expected_old[node]=nodes[node]
    power=sx.loads((HW/'validation/phase19/erc-cleanup/power-before.kicad_sch').read_text(encoding='utf8'))
    for item in change['removed_objects']:power.remove(sx.loads(item))
    power.extend(sx.loads(item) for item in change['added_objects'])
    assert sx.loads((HW/'schematics/power.kicad_sch').read_text(encoding='utf8'))==power
    power_nc_reviewed=True
assert {node:net for node,net in nodes.items() if node[0] in oc}==expected_old,'Unexpected original node/net assignment change'
assert len(oc)==188 and len(components)==200
for ref in oc:assert one(oc[ref],'value')[1]==one(components[ref],'value')[1]
checks=[]
def same(*ns):assert len({nodes[n] for n in ns})==1,ns
for pad,module in [('P1','69'),('P2','70'),('P3','72'),('P5','71'),('P7','67'),('P8','68')]:
    same(('J5',pad),('U1',module))
same(('J5','P4'),('JP3','2'));same(('J5','P6'),('J5','GND'),('TP5','1'))
same(('J5','CD'),('U1','81'),('R51','2'));same(('R51','1'),('J5','P4'))
assert nodes['J5','CD']!=nodes['J5','P2']
checks.append('GCT P1-P8 pin assignment and normally-open CD-to-VSS topology match manufacturer drawing; GPIO53 detects active-low')
for ref,pad in [('R46','P3'),('R47','P7'),('R48','P8'),('R49','P1'),('R50','P2')]:
    same((ref,'1'),('J5','P4'));same((ref,'2'),('J5',pad));assert one(components[ref],'value')[1]=='10k 1%'
assert not any(n[0].startswith('R') and n[0] not in oc for n in nets[nodes['J5','P5']])
checks.append('Five10k pull-ups cover CMD/DAT0-3, including unused1-bit lines; no CLK pull-up; card detect separate')
for ref in ['C22','C23']:same((ref,'1'),('J5','P4'));same((ref,'2'),('J5','P6'))
for ref,a,b in [('U7','P3','P7'),('U8','P5','P8'),('U9','P1','P2')]:
    same((ref,'1'),(ref,'6'),('J5',a));same((ref,'3'),(ref,'4'),('J5',b))
    same((ref,'2'),('J5','P6'));same((ref,'5'),('J5','P4'))
checks.append('All six SD signal lines reach ST dual-channel protection; pin2 ground/pin5 supply correct; supply decoupling connected')
# Keep default-disabled charging and reviewed power settings untouched.
for ref,value in [('R1','3.09k 1%'),('R2','1.78k 1%'),('R30','470k 1%'),('R31','150k 1%'),('R38','68.1k 1%')]:
    assert one(components[ref],'value')[1]==value
same(('U2','4'),('JP1','1'),('R3','2'));same(('R3','1'),('U2','10'))
same(('JP1','2'),('U2','8'));assert nodes['JP1','1']!=nodes['JP1','2']
checks.append('Charger disable jumper remains open/separate; current/timer and buck-boost divider values unchanged')
before=json.loads((V/'before-hashes.json').read_text());unchanged=[]
for name,sha in before.items():
    normal=name.replace('\\','/')
    if normal.endswith('schematics/storage.kicad_sch') or normal.endswith('libraries/symbols/popcalc.kicad_sym'):continue
    if normal.endswith('schematics/power.kicad_sch') and power_nc_reviewed:continue
    assert hashlib.sha256((HW.parent/name).read_bytes()).hexdigest()==sha,name;unchanged.append(name)
erc=json.loads((V/'erc-after.json').read_text());violations=[x for sheet in erc['sheets'] for x in sheet['violations']]
errors=[x for x in violations if x['severity']=='error'];assert not errors,errors
report={'status':'PASS','references_before':188,'references_after':200,'old_node_net_assignments_preserved':len(old)-(2 if power_nc_reviewed else 0),
    'later_unused_U2_status_NCs_exactly_reviewed':power_nc_reviewed,
    'checks':checks,'protected_sources_unchanged':unchanged,
    'ERC':dict(collections.Counter(v['severity'] for v in violations)),
    'physical_validation':False,'scope':'Static schematic/netlist checks; no routing, card hardware execution, SI/ESD or physical power validation'}
(V/'acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
