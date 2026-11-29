"""Isolated NC endpoint/direction logic, not selected production hardware.

Normally closed contacts HIGH=clear, open=stop that direction. Broken wires
inhibit motion toward the affected end but are not separately diagnosed.
"""
import copy
import csv
import json
import subprocess
import sys
from pathlib import Path
from kicad_native import Sheet,cache,sx,one,children
from phase27_motor_permit_review import sha,dump,RAIL

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/phase27-motor-endpoints'
V=P/'evidence'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
PARTS={
 'U1201':('SN74LVC2G17DBVR',{'1':('1A','input','UP_RAW'),'2':('GND','power_in','GND'),
    '3':('2A','input','DOWN_RAW'),'4':('2Y','output','DOWN_CLEAR_H'),
    '5':('VCC','power_in',RAIL),'6':('1Y','output','UP_CLEAR_H')}),
 'U1202':('74LVC1G157GW',{'1':('I1','input','UP_CLEAR_H'),'2':('GND','power_in','GND'),
    '3':('I0','input','DOWN_CLEAR_H'),'4':('Y','output','DIRECTION_CLEAR_H'),
    '5':('VCC','power_in',RAIL),'6':('S','input','DRIVER_DIR_3V3')}),
 'U1203':('SN74LVC1G11DBVR',{'1':('A','input','DIRECTION_CLEAR_H'),'2':('GND','power_in','GND'),
    '3':('B','input','DRIVER_FAULT_FAST_N'),'4':('Y','output','SAFETY_OK_FAST'),
    '5':('VCC','power_in',RAIL),'6':('C','input','POWER_FORCE_OK_FAST_H')})}
RESISTORS=[('R1201','1k SERIES / MPN PENDING','UP_CONTACT_RETURN','UP_RAW'),
           ('R1202','10k DEFAULT STOP / MPN PENDING','UP_RAW','GND'),
           ('R1203','1k SERIES / MPN PENDING','DOWN_CONTACT_RETURN','DOWN_RAW'),
           ('R1204','10k DEFAULT STOP / MPN PENDING','DOWN_RAW','GND'),
           ('R1205','10k DEFAULT DIR / MPN PENDING','DRIVER_DIR_3V3','GND'),
           ('R1206','10k DEFAULT INHIBIT / MPN PENDING','DRIVER_FAULT_FAST_N','GND'),
           ('R1207','10k DEFAULT INHIBIT / MPN PENDING','POWER_FORCE_OK_FAST_H','GND'),
           ('R1208','10k DEFAULT INHIBIT / MPN PENDING','SAFETY_OK_FAST','GND')]
CAPACITORS=[('C1201','1nF FILTER STUDY','UP_RAW','GND'),('C1202','1nF FILTER STUDY','DOWN_RAW','GND')]
CAPACITORS += [(f'C120{i}','100nF LOCAL BYPASS / MPN PENDING',RAIL,'GND') for i in range(3,6)]
CONTACTS=[('SW1201','UNSELECTED NC UPPER CONTACT',RAIL,'UP_CONTACT_RETURN'),
          ('SW1202','UNSELECTED NC LOWER CONTACT',RAIL,'DOWN_CONTACT_RETURN')]


def validate_nodes(nodes):
    for ref,(_,pins) in PARTS.items():
        for pin,(_,_,net) in pins.items():assert nodes[ref,pin]==net,(ref,pin,net)
    for ref,_,a,b in RESISTORS+CAPACITORS+CONTACTS:
        assert (nodes[ref,'1'],nodes[ref,'2'])==(a,b),ref


def main():
    P.mkdir(parents=True,exist_ok=True);V.mkdir(exist_ok=True)
    protected=json.loads((ROOT/'hardware/validation/phase27-j1-approved/source-after.json').read_text())
    for p in ['hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d',
              'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d']:
        protected[p]=sha(ROOT/p)
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    w=Sheet('phase27-endpoints-review','UNAPPROVED NC ENDPOINT SAFETY INPUT STUDY',1);library=[]
    for i,(ref,(mpn,pins)) in enumerate(PARTS.items()):
        name=ref+'_REVIEW';lib='EndpointReview:'+name
        pin_text=''
        for index,(number,(label,kind,_)) in enumerate(pins.items()):
            left=index<3;x=-15.24 if left else 15.24;y=5.08-(index if left else index-3)*5.08
            pin_text+=f'(pin {kind} line(at {x} {y} {0 if left else 180})(length 5.08)(name "{label}"(effects(font(size 1 1))))(number "{number}"(effects(font(size 1 1)))))'
        symbol=sx.loads(f'''(symbol "{lib}"(pin_names(offset .5))(in_bom yes)(on_board yes)
        (property "Reference" "U"(at 0 17.78 0)(effects(font(size 1 1))))
        (property "Value" "{mpn}"(at 0 15.24 0)(effects(font(size 1 1))))
        (property "Footprint" ""(at 0 0 0)(effects(font(size 1 1))(hide yes)))
        (symbol "{name}_0_1"(rectangle(start -10.16 10.16)(end 10.16 -10.16)(stroke(width 0)(type default))(fill(type background))))
        (symbol "{name}_1_1" {pin_text}))''')
        cache[lib]=symbol;local=copy.deepcopy(symbol);local[1]=name;library.append(local)
        x=76.2+i*127;y=68.58
        w.component(lib,ref,mpn+' UNAPPROVED',x,y,{n:v[2] for n,v in pins.items()},footprint='',mpn=mpn,refpos=(x-25.4,y-22.86))
    (P/'endpoint-review.kicad_sym').write_text('(kicad_symbol_lib (version 20241229) (generator "popcalc_review") '+''.join(sx.dumps(s) for s in library)+')\n',encoding='utf8')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "EndpointReview") (type "KiCad") (uri "${KIPRJMOD}/endpoint-review.kicad_sym") (options "") (descr "Unapproved NC endpoint logic")))\n')
    passives=RESISTORS+CAPACITORS
    for i,(ref,value,a,b) in enumerate(passives):
        x=38.1+i%6*76.2;y=208.28+i//6*40.64
        w.component('Device:R' if ref[0]=='R' else 'Device:C',ref,value,x,y,{'1':a,'2':b},footprint='',refpos=(x+25.4,y-2.54))
    for i,(ref,value,a,b) in enumerate(CONTACTS):
        w.component('Switch:SW_Push_Open',ref,value,76.2+i*127,139.7,{'1':a,'2':b},footprint='',refpos=(76.2+i*127,121.92))
    for ref,y,nets in [('X1201',83.82,['DRIVER_DIR_3V3','DRIVER_FAULT_FAST_N','POWER_FORCE_OK_FAST_H',RAIL,'GND']),
                       ('X1202',139.7,['SAFETY_OK_FAST','UP_CLEAR_H','DOWN_CLEAR_H','GND'])]:
        w.component('Connector_Generic:Conn_01x0'+str(len(nets)),ref,'NONPHYSICAL BOUNDARY',487.68,y,
                    {str(i+1):net for i,net in enumerate(nets)},footprint='',refpos=(454.66,y-15.24))
    for i,item in enumerate(w.objects):
        if any('(reference "'+r+'"' in item for r in ['X1201','X1202']):
            w.objects[i]=item.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    for i,net in enumerate(['GND',RAIL]):w.component('power:PWR_FLAG',f'#FLG120{i}','PWR_FLAG',487.68+i*38.1,281.94,{'1':net},footprint='')
    w.text('ISOLATED UNAPPROVED CIRCUIT. NO SENSOR MPN, CONNECTOR, GPIO, DRIVER OR POWER RAIL ADOPTED.\nNC contact closed away from endpoint: HIGH=CLEAR. Contact or return wire open: LOW=STOP toward that end.\nDIR HIGH selects UP. Physical motor polarity and endpoint association MUST be verified with a logic-load fixture first.\nPOWER_FORCE_OK_FAST_H is NOT IMPLEMENTED here: no obstruction/force sensor or power-good supervisor is supplied.',20.32,330.2,1.1)
    w.text('Output goes to the existing timer/latch SAFETY_OK_FAST boundary after approval, not directly around the latch to STBY.\nEndpoint trip must latch off while ARM stays HIGH. Explicit disarm then direction change permits commanded recovery away.\nDo not change DIR while armed. Driver setup/hold, input conditioning, loaded edge rates, bounce and motion stopping distance are unqualified.\nShorted NC contact/return to rail or stuck-HIGH buffer/gate can defeat endpoint protection. This is NOT a complete safety system.',20.32,368.3,1.1)
    sheet=P/'endpoint-review.kicad_sch'
    sheet.write_text(f'(kicad_sch (version 20250114)(generator "eeschema")(uuid "{w.id}")(paper "A2")(title_block(title "UNAPPROVED NC endpoint study")(date "2026-10-25")(rev "REVIEW ONLY"))(lib_symbols '+''.join(sx.dumps(s) for s in w.libs.values())+')\n'+'\n'.join(w.objects)+'(embedded_fonts no))\n',encoding='utf8')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    dump(P/'endpoint-review.kicad_pro',project)
    commands=[]
    def run(name,args):
        r=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (V/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf8')
        commands.append({'name':name,'command':list(map(str,args)),'returncode':r.returncode})
        dump(V/'commands.json',commands);assert r.returncode==0,(name,r.stderr)
    run('netlist',[K,'sch','export','netlist','-o',V/'review.net',sheet])
    run('ERC',[K,'sch','erc','--format','json','-o',V/'erc.json',sheet])
    run('SVG',[K,'sch','export','svg','-o',V/'svg',sheet])
    tree=sx.loads((V/'review.net').read_text())
    nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1].removeprefix('/')
           for net in one(tree,'nets')[1:] for n in children(net,'node')}
    validate_nodes(nodes)
    violations=[v for s in json.loads((V/'erc.json').read_text())['sheets'] for v in s['violations']]
    assert not violations,violations
    run('tests',[sys.executable,Path(__file__).with_name('phase27_endpoint_test.py')])
    with (P/'pin-net-review.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['reference','pin','exported_net']);wr.writerows((r,n,v) for (r,n),v in sorted(nodes.items()) if not r.startswith(('#','X')))
    with (P/'bom-review.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['reference','candidate_or_function','footprint','status'])
        for r,(mpn,_) in PARTS.items():wr.writerow([r,mpn,'','UNAPPROVED; final order/land/height/stock pending'])
        for r,value,_,_ in passives+CONTACTS:wr.writerow([r,value,'','UNSELECTED MPN / PACKAGE / RATING'])
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    dump(V/'audit.json',{'result':'ISOLATED ENDPOINT CONNECTIVITY/ERC/IDEAL LOGIC PASS; HARDWARE UNQUALIFIED',
        'ERC_errors':0,'ERC_warnings':0,'connected_IC_terminals':18,'physical_study_parts':18,
        'truth_table_cases':32,'production_unchanged':True,'physical_tested':False,
        'PCB_sha256':protected['hardware/popcalc.kicad_pcb'],'protected_sha256':protected,
        'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),Path(__file__).with_name('phase27_endpoint_test.py'),sheet,P/'endpoint-review.kicad_sym']},
        'missing_subsystems':['actual NC endpoint parts/geometry','force/obstruction sensing','power-good/reset','edge/timing/rail and physical direction validation']})
    import pymupdf
    out=Path(r'D:/popcalc-offload/phase27-endpoints');out.mkdir(exist_ok=True)
    doc=pymupdf.open(next((V/'svg').glob('*.svg')))
    doc[0].get_pixmap(matrix=pymupdf.Matrix(1.3,1.3)).save(str(out/'review-render.png'));doc.close()
    print('PASS: isolated ERC0/0;18 connected IC pins;32 truth cases and restart/fault tests; no production changes')


if __name__=='__main__':main()
