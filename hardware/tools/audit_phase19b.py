"""Independent Phase19B source/netlist/ERC/power acceptance audit.

Never modifies PCB, routing, outline or circuit connectivity.
"""
from pathlib import Path
import collections,csv,hashlib,json,math,re
import sexpdata as sx

H=Path(__file__).resolve().parents[1];V=H/'validation/phase19b'
tag=lambda x:str(x[0]) if isinstance(x,list) and x else ''
one=lambda x,k:next(y for y in x if tag(y)==k)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
def netlist(path):
    d=sx.loads(path.read_text(encoding='utf8'));nodes={};nets={}
    for n in one(d,'nets')[1:]:
        name=one(n,'name')[1];nets[name]={(one(z,'ref')[1],str(one(z,'pin')[1])) for z in n if tag(z)=='node'}
        for node in nets[name]:assert node not in nodes;nodes[node]=name
    return nodes,nets,{one(c,'ref')[1]:c for c in one(d,'components')[1:]}
old,_,oc=netlist(V/'before.net');nodes,nets,comps=netlist(V/'final.net')
assert set(old)==set(nodes) and set(oc)==set(comps) and len(comps)==200
changes={node:(old[node],nodes[node]) for node in old if old[node]!=nodes[node]}
assert set(changes)=={('U1','27'),('U1','28')}
for node in changes:assert nodes[node].startswith('unconnected-') and nets[nodes[node]]=={node}
fpchanges={}
for ref in oc:
    assert one(oc[ref],'value')[1]==one(comps[ref],'value')[1]
    get=lambda c,k:next((x[1] for x in c if tag(x)==k),'')
    if get(oc[ref],'footprint')!=get(comps[ref],'footprint'):fpchanges[ref]=[get(oc[ref],'footprint'),get(comps[ref],'footprint')]
assert set(fpchanges)=={'J5','L1'}
before=json.loads((V/'before-hashes.json').read_text())
for path in ['hardware/popcalc.kicad_pcb','hardware/popcalc.kicad_pro','hardware/schematics/keypad.kicad_sch',
    'hardware/schematics/usb.kicad_sch','hardware/schematics/debug.kicad_sch','hardware/schematics/exam.kicad_sch']:
    assert sha(H.parent/path)==before[path],path
plan=json.loads((H/'docs/gpio-plan.json').read_text());oldplan=json.loads((V/'before/docs/gpio-plan.json').read_text())
assert plan=={k:v for k,v in oldplan.items() if k not in ['GPIO12','GPIO13']}
for name in ['popcalc','processor','display']:
    path=H/('popcalc.kicad_sch' if name=='popcalc' else f'schematics/{name}.kicad_sch')
    d=sx.loads(path.read_text(encoding='utf8'))
    assert not [x for x in d if tag(x) in ['label','hierarchical_label'] and x[1] in ['TOUCH_INT_N','TOUCH_RST_N']]
    if name=='display':assert not [x for x in d if tag(x) in ['label','hierarchical_label'] and x[1] in ['CTRL_SDA','CTRL_SCL']]

def same(*ns):assert len({nodes[n] for n in ns})==1,ns
same(('U2','4'),('JP1','1'),('R3','2'));same(('R3','1'),('U2','10'),('U2','11'))
same(('JP1','2'),('U2','8'));assert nodes['JP1','1']!=nodes['JP1','2']
for pin in ['7','9']:assert nets[nodes['U2',pin]]=={('U2',pin)} and nodes['U2',pin].startswith('unconnected-')
same(('R36','1'),('U2','6'));same(('R36','2'),('U2','8'))
same(('R37','1'),('U2','5'));same(('R37','2'),('U2','8'))
assert one(comps['R3'],'value')[1]=='10k' and one(comps['R36'],'value')[1]=='100k' and one(comps['R37'],'value')[1]=='100k'
same(('U4','12'),('U4','13'),('U2','10'));same(('U4','4'),('U4','10'),('U4','15'),('U2','8'))
same(('U4','7'),('U4','8'),('JP3','1'));same(('U4','11'),('L1','1'));same(('U4','9'),('L1','2'))
same(('U4','5'),('R30','2'),('R31','1'));same(('R30','1'),('U4','7'));same(('R31','2'),('U4','4'))
same(('U4','3'),('C12','1'));assert len(nets[nodes['U4','3']])==2
assert len({nodes['JP3',p] for p in ['1','2','3']})==3
for pad,upin in [('P1','69'),('P2','70'),('P3','72'),('P5','71'),('P7','67'),('P8','68')]:same(('J5',pad),('U1',upin))
same(('J5','CD'),('U1','81'),('R51','2'));assert nodes['J5','CD']!=nodes['J5','P2']
same(('J5','P6'),('J5','GND'),('U2','8'));same(('J5','P4'),('JP3','2'))
for ref,pad in [('R46','P3'),('R47','P7'),('R48','P8'),('R49','P1'),('R50','P2')]:same((ref,'1'),('J5','P4'));same((ref,'2'),('J5',pad))
for ref,a,b in [('U7','P3','P7'),('U8','P5','P8'),('U9','P1','P2')]:
    same((ref,'1'),(ref,'6'),('J5',a));same((ref,'3'),(ref,'4'),('J5',b));same((ref,'2'),('J5','P6'));same((ref,'5'),('J5','P4'))
for ref,capin,capout,pull,qod in [('U5','C18','C19','R41','R43'),('U6','C20','C21','R42','R44')]:
    same((ref,'1'),(capin,'1'),('JP3','2'));same((ref,'6'),(capout,'1'),(qod,'1'))
    same((ref,'5'),(qod,'2'));same((ref,'3'),(pull,'1'));same((ref,'2'),(pull,'2'),('U2','8'))
def resistance(ref):
    value=one(comps[ref],'value')[1];m=re.match(r'([\d.]+)([kM]?)',value);return float(m[1])*{'':1,'k':1e3,'M':1e6}[m[2]]
top,bottom=resistance('R30'),resistance('R31');vout=.8*(1+top/bottom)
power={'scope':'Datasheet-based calculations and sensitivities, NOT measured performance',
 'regulator_feedback_nominal_V':vout,
 'regulator_divider_and_PFM_upper_V':.8*1.03*(1+top*1.01/(bottom*.99)),
 'charge_setting_typ_A':890/resistance('R2'),'charge_setting_1pct_range_A':[797/(resistance('R2')*1.01),975/(resistance('R2')*.99)],
 'resistor_input_limit_typ_A_range_at_500mA_boundary':[1525/resistance('R1'),1610/resistance('R1')],
 'resistor_input_limit_conservative_range_A':[1330/(resistance('R1')*1.01),1720/(resistance('R1')*.99)],
 'minimum_nominal_RILIM_1pct_for_500mA_cap_ohm':1720/(.5*.99),
 'timer_nominal_hours':resistance('R38')*48/360000,
 'enable_cutoff_typ_V':[(resistance('R33')+resistance('R34'))/resistance('R34')*t for t in [.7,.8]],
 'capacitors_nominal_uF':{'regulator_input':30,'regulator_output':98,'SD':10.1},
 'inductor_datasheet_25C':{'L_uH':1.5,'tolerance_pct':20,'DCR_typ_mohm':14.4,'DCR_max_mohm':15.8,'Isat_10_20_30pct_drop_A':[4.1,4.4,4.6]},
 'load_sensitivities':[],'charging_disable':'JP1 open;10k pulls CE to SYS_RAW independently of firmware',
 'SD_IO_critical':'3.3V external signal pulls independent of LDO4-controlled bank: module/chip reset-default discrepancy and reset isolation/power sequencing require resolution'}
for eta in [.8,.9]:
    vin=2.85;iout=1.8;duty=1-vin/3.3;pin=3.3*iout/eta;peak=iout/(eta*(1-duty))+vin*duty/(2*2.1e6*1.05e-6)
    power['load_sensitivities'].append({'Vin_V':vin,'Iout_A':iout,'efficiency_assumed':eta,'input_average_A':pin/vin,'total_conversion_loss_W':pin-3.3*iout,'inductor_peak_sensitivity_A':peak})
assert abs(vout-3.3066666667)<1e-8 and power['charge_setting_1pct_range_A'][1]>.55
(V/'power-calculations.json').write_text(json.dumps(power,indent=2)+'\n')
def violations(file):return [z for s in json.loads(file.read_text())['sheets'] for z in s['violations']]
baseline=violations(V/'erc-before.json');final=violations(V/'erc-final.json')
assert len(baseline)==170 and len(final)==150 and all(x['severity']=='warning' and x['type']=='isolated_pin_label' for x in final)
assert json.loads((V/'erc-before.json').read_text())['ignored_checks']==json.loads((V/'erc-final.json').read_text())['ignored_checks']
group=collections.defaultdict(list)
for warning in final:group[warning['items'][0]['description'].split("'")[1]].append(warning)
register=[]
for signal,items in sorted(group.items()):
    category='D' if signal in ['CAM_POSITION_N','EXAM_SENSE_N','RF_ANT_50R'] else 'A'
    dependency=('Exact sensor/driver carrier, clock/rails and connector' if signal.startswith(('CSI_','CAM_')) else
        'HOTHMI exact revision/mate and approved panel/backlight supply' if signal.startswith(('DSI_','LCD_')) else
        'Endpoint voltage, module pull-up inventory and off-state isolation' if signal.startswith('CTRL_') else
        'Exam hardware requirements/threat model' if signal.startswith('EXAM_') else 'Module antenna option, RF feed and enclosure window')
    register.append({'signal':signal,'class':category,'warnings':len(items),'root_cause':'Only one real component pin; endpoint absent',
        'correction_possible_now':False,'required_action':dependency,'items':[i for w in items for i in w['items']]})
assert len(register)==21
(V/'erc-register.json').write_text(json.dumps({'open':register,'resolved':[{'class':'B','signals':['TOUCH_INT_N','TOUCH_RST_N'],'warnings':14},
    {'class':'B','signals':['Display branch of CTRL_SDA','Display branch of CTRL_SCL'],'warnings':6}],
    'class_C':'Shared I2C expansion reservation retained on storage sheet; not a completed endpoint or pull-up source'},indent=2)+'\n')
report={'status':'PASS within explicit partial-closure scope','components':200,
 'unchanged_pin_net_assignments':len(nodes)-2,'intentional_new_NC_nodes':[list(x) for x in changes],
 'only_footprint_changes':fpchanges,'ERC_before':{'errors':0,'warnings':170},'ERC_final':{'errors':0,'warnings':150},
 'rules_and_project_unchanged':True,'PCB_sha256':sha(H/'popcalc.kicad_pcb'),'PCB_unchanged':True,
 'pending_PCB_net_updates':[['U1','27','Old TOUCH_INT_N pad net retained in untouched PCB'],['U1','28','Old TOUCH_RST_N pad net retained in untouched PCB']],
 'physical_tests_performed':False,'charging_enabled':False,'flash_architecture_changed':False,'new_hardware_selected':False}
(V/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
