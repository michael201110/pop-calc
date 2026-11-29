"""Audit exported KiCad net connectivity against essential design constraints.

Run after exporting validation/popcalc.net. This reads the KiCad result; it does
not import the generator or assume successful file parsing implies connectivity.
"""
from pathlib import Path
import collections, csv, json, sys
import sexpdata as sx

root=Path(__file__).resolve().parents[1]
def tag(x): return str(x[0]) if isinstance(x,list) and x else ''
def one(x,k): return next(y for y in x if tag(y)==k)
input_path=Path(sys.argv[1]) if len(sys.argv)>1 else root/'validation/popcalc.net'
output_path=Path(sys.argv[2]) if len(sys.argv)>2 else root/'validation/netlist-audit.json'
data=sx.loads(input_path.read_text(encoding='utf8'))
by_node={};nets={}
for n in one(data,'nets')[1:]:
    name=one(n,'name')[1]
    ns={(one(z,'ref')[1],str(one(z,'pin')[1])) for z in n if tag(z)=='node'}
    nets[name]=ns
    for node in ns:
        assert node not in by_node, f'Duplicate component pad in netlist: {node}'
        by_node[node]=name
checks=[]
def same(*nodes):
    values=[by_node[n] for n in nodes]
    assert len(set(values))==1, f'Expected connection: {list(zip(nodes,values))}'
def separate(a,b): assert by_node[a]!=by_node[b], f'Unexpected short: {a}, {b}'

# Compare every external U1 pad against the reviewed manufacturer map.
rows=list(csv.DictReader((root/'docs/module-pin-map.csv').open(encoding='utf8')))
assert len(rows)==88
assert {str(i) for i in range(1,89)}=={p for r,p in by_node if r=='U1'}
for r in rows:
    net=by_node['U1',r['module_pad']];want=r['net_or_external_NC']
    if want.startswith('NC'):
        assert net.startswith('unconnected-'), (r,net)
        assert len(nets[net])==1, (r,net,nets[net])
    elif want in ['+3V3','GND']: assert net==want,(r,net)
    else: assert net=='/'+want,(r,net)
checks.append('All 88 module pads match the documented map; deliberate carrier NCs are isolated.')

# USB orientation, PHY selection, ESD and independent CC resistors.
same(('J1','A6'),('J1','B6'),('U1','51'),('U3','1'),('U3','6'))
same(('J1','A7'),('J1','B7'),('U1','50'),('U3','3'),('U3','4'))
same(('J1','A4'),('J1','A9'),('J1','B4'),('J1','B9'),('U2','13'),('U3','5'))
same(('J1','A5'),('R6','1'));same(('J1','B5'),('R7','1'))
same(('R6','2'),('R7','2'),('U3','2'),('J1','A1'))
separate(('J1','A5'),('J1','B5'));separate(('U1','50'),('U1','51'))
separate(('J1','A4'),('J3','1'))
checks.append('USB2 orientations, module PHY pads, data ESD, VBUS and separate CC Rd paths verified.')

# No accidental connection from unregulated charger output/battery to module supply.
same(('U1','84'),('U1','85'),('U1','86'),('JP3','2'))
same(('U2','10'),('U2','11'),('R3','1'))
same(('U2','2'),('U2','3'),('F1','2'),('Q1','2'))
same(('J2','1'),('F1','1'));separate(('F1','1'),('F1','2'))
same(('U2','1'),('J2','3'));same(('U2','4'),('R3','2'),('JP1','1'))
same(('U2','8'),('U2','17'),('J2','2'),('Q2','2'))
same(('U2','6'),('R36','1'),('U1','73'))
same(('U2','5'),('R37','1'),('U1','74'))
same(('Q1','3'),('R4','1'));same(('Q1','1'),('Q2','3'),('R39','2'))
same(('Q1','2'),('R39','1'));same(('Q2','1'),('JP3','2'))
same(('Q3','1'),('Q1','1'));same(('Q3','2'),('Q2','2'))
same(('Q3','3'),('R45','2'));same(('R45','1'),('U1','77'))
same(('U1','77'),('R4','2'),('R5','1'),('C6','1'))
for node in [('U2','10'),('J2','1'),('R4','1')]:separate(node,('J3','1'))
separate(('JP1','1'),('JP1','2'))
checks.append('Pack fuse, charger EN control/defaults, PMOS source/drain and automatic monitor isolation connections verified.')

# Regulator terminal map and selectable bench rail. There is no fictitious EP16.
assert {p for r,p in by_node if r=='U4'}=={str(i) for i in range(1,16)}
same(('U2','10'),('U4','12'),('U4','13'),('C9','1'),('C10','1'),('C11','1'))
same(('U4','11'),('L1','1'));same(('U4','9'),('L1','2'))
same(('U4','7'),('U4','8'),('R30','1'),('JP3','1'),('C13','1'),('C14','1'),('C15','1'),('C16','1'),('C17','1'))
same(('U4','5'),('R30','2'),('R31','1'))
same(('U4','3'),('C12','1'));assert len(nets[by_node['U4','3']])==2
same(('U4','1'),('R32','2'));same(('R32','1'),('U4','12'))
same(('U4','14'),('R33','2'),('R34','1'),('SW53','1'))
same(('U4','4'),('U4','10'),('U4','15'),('R31','2'),('R34','2'),('SW53','2'))
assert by_node['U4','6'].startswith('unconnected-')
same(('J3','1'),('JP3','3'));assert len({by_node['JP3',str(i)] for i in [1,2,3]})==3
checks.append('All 15 regulator terminals, filter/divider, UVLO, PFM, un-loaded VAUX, and three separate bench-selector nets verified.')
for u,r,rail,en in [('U5','R43','TP7',('U1','58')),('U6','R44','TP8',('U1','75'))]:
    same((u,'1'),('JP3','2'));same((u,'3'),en)
    same((u,'6'),(r,'1'),(rail,'1'));same((u,'5'),(r,'2'))
    separate((u,'5'),(u,'6'));assert by_node[u,'4'].startswith('unconnected-')
checks.append('Camera/display default-off load switches, GPIO controls and distinct bounded QOD discharge paths verified.')

# 49 distinct key paths, correct diode polarity and no rows/columns shorted.
rowpads=[29,30,31,32,55,56,57];colpads=[17,18,19,20,22,23,24]
keynets=set()
for r in range(7):
    for c in range(7):
        i=7*r+c+1;d=f'D{i}';sw=f'SW{i}'
        same((d,'1'),('U1',str(rowpads[r])))
        same((d,'2'),(sw,'1'))
        same((sw,'2'),('U1',str(colpads[c])),(f'R{20+c}','2'))
        seriesnet=by_node[d,'2'];assert len(nets[seriesnet])==2
        assert seriesnet not in keynets;keynets.add(seriesnet)
assert len({by_node['U1',str(n)] for n in rowpads+colpads})==14
checks.append('49 unique switch/diode paths verified: cathodes at rows, anodes through keys to LP columns; 14 distinct matrix nets.')

# Debug controls must not ground the whole module power rail.
same(('U1','87'),('R8','2'),('C8','1'),('SW50','1'),('TP1','1'))
same(('U1','62'),('SW51','1'),('R9','2'),('TP2','1'))
separate(('U1','87'),('JP3','2'));separate(('U1','62'),('JP3','2'))
checks.append('P4 reset/boot/test-point connectivity verified independently of the power rail.')

for p in sorted((root/'schematics').glob('*.kicad_sch')):
    sx.loads(p.read_text(encoding='utf8'))
sx.loads((root/'popcalc.kicad_sch').read_text(encoding='utf8'))
result={'status':'PASS','checks':checks,'module_pads':88,'key_paths':49,'schematic_files':10,'net_count':len(nets),'scope':'Static exported-netlist audit only; not electrical simulation or fabrication approval.'}
output_path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
