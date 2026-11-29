"""Isolated alternative to the known open-RSET timer failure; never production.

Two independent SET/DIV networks and ANDed windows cover a single frozen timer
in the ideal model. Shared gate/rail/latch failures remain explicit counterexamples.
"""
import copy
import csv
import json
import subprocess
import sys
from pathlib import Path
from phase27_motor_permit_review import PARTS as ORIGINAL, RESISTORS as OLD_R, RAIL, timing, sha, dump
from kicad_native import Sheet, cache, sx, one, children

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/phase27-motor-permit/dual-timer'
V=P/'evidence'
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
PARTS=copy.deepcopy(ORIGINAL)
PARTS['U1001'][1]['3']=('SET','passive','TIMER_A_SET')
PARTS['U1001'][1]['4']=('DIV','input','TIMER_A_DIV')
PARTS['U1001'][1]['6']=('OUT','output','WINDOW_A_H')
PARTS['U1006']=('LTC6993IS6-1#TRMPBF',{
    '1':('TRIG','input','ARM_3V3'),'2':('GND','power_in','GND'),
    '3':('SET','passive','TIMER_B_SET'),'4':('DIV','input','TIMER_B_DIV'),
    '5':('V+','power_in',RAIL),'6':('OUT','output','WINDOW_B_H')})
PARTS['U1007']=('SN74LVC1G08DBVR',{
    '1':('A','input','WINDOW_A_H'),'2':('B','input','WINDOW_B_H'),
    '3':('GND','power_in','GND'),'4':('Y','output','WINDOW_H'),
    '5':('VCC','power_in',RAIL)})
RESISTORS=[(r,v,n1.replace('TIMER_SET','TIMER_A_SET').replace('TIMER_DIV','TIMER_A_DIV'),
            n2.replace('TIMER_SET','TIMER_A_SET').replace('TIMER_DIV','TIMER_A_DIV')) for r,v,n1,n2 in OLD_R]
RESISTORS += [('R1007','100k 1% INDEPENDENT B RSET STUDY','TIMER_B_SET','GND'),
              ('R1008','1M 1% INDEPENDENT B DIV TOP STUDY',RAIL,'TIMER_B_DIV'),
              ('R1009','887k 1% INDEPENDENT B DIV BOTTOM STUDY','TIMER_B_DIV','GND')]


def validate_nodes(nodes):
    for ref,(_,pins) in PARTS.items():
        for number,(_,_,net) in pins.items():
            if net is not None:assert nodes[ref,number]==net,(ref,number,net)
    for ref,_,a,b in RESISTORS:assert (nodes[ref,'1'],nodes[ref,'2'])==(a,b),ref
    for i in range(1,8):assert (nodes[f'C100{i}','1'],nodes[f'C100{i}','2'])==(RAIL,'GND')
    assert nodes['U1001','3']!=nodes['U1006','3']
    assert nodes['U1001','4']!=nodes['U1006','4']


def main():
    P.mkdir(parents=True,exist_ok=True); V.mkdir(exist_ok=True)
    protected=json.loads((ROOT/'hardware/validation/phase27-j1-approved/source-after.json').read_text())
    for p in ['hardware/rev1/proposals/phase27-motor-permit/motor-permit-review.kicad_sch',
              'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d',
              'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d']:
        protected[p]=sha(ROOT/p)
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    w=Sheet('phase27-dual-timer-review','UNAPPROVED DUAL TIMER OPEN-RSET COMPARISON',1)
    library=[]
    for i,(ref,(mpn,pins)) in enumerate(PARTS.items()):
        name=ref+'_REVIEW'; lib='DualTimerReview:'+name; half=(len(pins)+1)//2; height=2.54*(half+1)
        pin_text=''
        for index,(number,(label,kind,_)) in enumerate(pins.items()):
            left=index<half; x=-15.24 if left else 15.24
            y=(half-1)*2.54-(index if left else index-half)*5.08
            pin_text+=f'(pin {kind} line (at {x} {y} {0 if left else 180}) (length 5.08) (name "{label}" (effects(font(size 1 1)))) (number "{number}" (effects(font(size 1 1)))))'
        symbol=sx.loads(f'''(symbol "{lib}" (pin_names(offset .5)) (in_bom yes)(on_board yes)
        (property "Reference" "U" (at 0 {height+5} 0)(effects(font(size 1 1))))
        (property "Value" "{mpn}" (at 0 {height+2} 0)(effects(font(size 1 1))))
        (property "Footprint" "" (at 0 0 0)(effects(font(size 1 1))(hide yes)))
        (symbol "{name}_0_1"(rectangle(start -10.16 {height})(end 10.16 {-height})(stroke(width 0)(type default))(fill(type background))))
        (symbol "{name}_1_1" {pin_text}))''')
        cache[lib]=symbol; local=copy.deepcopy(symbol);local[1]=name;library.append(local)
        x=76.2+i%3*127; y=58.42+i//3*68.58
        w.component(lib,ref,mpn+' UNAPPROVED',x,y,{n:p[2] for n,p in pins.items()},footprint='',mpn=mpn,refpos=(x-27.94,y-24.13))
    (P/'dual-timer.kicad_sym').write_text('(kicad_symbol_lib (version 20241229) (generator "popcalc_review") '+''.join(sx.dumps(s) for s in library)+')\n',encoding='utf8')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "DualTimerReview") (type "KiCad") (uri "${KIPRJMOD}/dual-timer.kicad_sym") (options "") (descr "Unapproved dual timer comparison")))\n')
    for ref,y,nets in [('X1101',76.2,['ARM_3V3','SAFETY_OK_FAST',RAIL,'GND']),('X1102',121.92,['MOTOR_PERMIT_H','GND'])]:
        w.component('Connector_Generic:Conn_01x0'+str(len(nets)),ref,'NONPHYSICAL BOUNDARY',472.44,y,
                    {str(i+1):net for i,net in enumerate(nets)},footprint='',refpos=(444.5,y-12.7))
    for i,item in enumerate(w.objects):
        if any('(reference "'+r+'"' in item for r in ['X1101','X1102']):
            w.objects[i]=item.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    passives=RESISTORS+[(f'C100{i}','100nF LOCAL BYPASS / MPN UNSELECTED',RAIL,'GND') for i in range(1,8)]
    for i,(ref,val,a,b) in enumerate(passives):
        x=38.1+i%6*76.2; y=256.54+i//6*35.56
        w.component('Device:R' if ref[0]=='R' else 'Device:C',ref,val,x,y,{'1':a,'2':b},footprint='',refpos=(x+25.4,y-2.54))
    for i,net in enumerate(['GND',RAIL]):w.component('power:PWR_FLAG',f'#FLG110{i}','PWR_FLAG',492.76+i*40.64,320.04,{'1':net},footprint='')
    w.text('UNAPPROVED ISOLATED ALTERNATIVE. No motor, GPIO, rail selection or production integration.\nU1001/U1006: NON-RETRIGGERABLE -1; independent SET and DIV networks. WINDOW = A AND B.\nOne frozen-HIGH timer cannot prevent the healthy timer from removing the window in the ideal model.\nCOMMON GATE STUCK HIGH OR BOTH TIMING NETWORKS OPEN CAN STILL DEFEAT CUTOFF.',20.32,358.14,1.1)
    w.text('Not a complete fault-tolerant or certified safety circuit. No endpoint/obstruction/power-good sensing is supplied.\nCancel removes permit but cannot clear either running timer; early re-arm only receives the remaining overlap.\nNo safe time/force/driver/rail/package/sourcing or analog propagation/reset behavior is qualified.\nAll footprints remain intentionally unassigned;23 physical candidate parts, none adopted.',20.32,389.89,1.05)
    sheet=P/'dual-timer-review.kicad_sch'
    sheet.write_text(f'(kicad_sch(version 20250114)(generator "eeschema")(uuid "{w.id}")(paper "A2")(title_block(title "UNAPPROVED motor dual-timer comparison")(date "2026-10-25")(rev "REVIEW ONLY")) (lib_symbols '+''.join(sx.dumps(s) for s in w.libs.values())+')\n'+'\n'.join(w.objects)+'(embedded_fonts no))\n',encoding='utf8')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    dump(P/'dual-timer-review.kicad_pro',project)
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
    nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1].removeprefix('/') for net in one(tree,'nets')[1:] for n in children(net,'node')}
    validate_nodes(nodes)
    violations=[v for s in json.loads((V/'erc.json').read_text())['sheets'] for v in s['violations']]
    assert not violations,violations
    run('tests',[sys.executable,Path(__file__).with_name('phase27_dual_timer_test.py')])
    with (P/'pin-net-review.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['reference','pin','exported_net'])
        writer.writerows((r,n,net) for (r,n),net in sorted(nodes.items()) if not r.startswith(('#','X')))
    with (P/'bom-review.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['reference','candidate','footprint','status'])
        for r,(mpn,_) in PARTS.items():writer.writerow([r,mpn,'','UNAPPROVED / LAND HEIGHT PRICE SOURCING PENDING'])
        for r,value,_,_ in passives:writer.writerow([r,value,'','UNSELECTED MPN / DERATING TCR PENDING'])
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    dump(V/'audit.json',{'result':'ISOLATED CONNECTIVITY/ERC/MODEL CHECKS PASS; NOT SAFETY QUALIFIED',
         'ERC_errors':0,'ERC_warnings':0,'connected_IC_terminals':41,'physical_parts':23,
         'timing_screen':timing(),'production_unchanged':True,'protected_sha256':protected,
         'physical_tested':False,'production_part_adopted':False,'charging_enabled':False,
         'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),Path(__file__).with_name('phase27_dual_timer_test.py'),sheet,P/'dual-timer.kicad_sym']},
         'remaining_counterexamples':['both RSETs open','shared window gate stuck HIGH'],
         'scope':'Ideal logic coverage of one timer frozen HIGH, not all single faults or analog simulation'})
    import pymupdf
    image_dir=Path(r'D:/popcalc-offload/phase27-dual-timer');image_dir.mkdir(exist_ok=True)
    svg=pymupdf.open(next((V/'svg').glob('*.svg')))
    svg[0].get_pixmap(matrix=pymupdf.Matrix(1.3,1.3)).save(str(image_dir/'review-render.png'));svg.close()
    print('PASS: isolated ERC0/0;41 connected IC terminals;23 unapproved physical parts; production unchanged')


if __name__=='__main__':main()
