"""Build an isolated dual Hall end-position study. Never changes production sheets/PCB."""
from pathlib import Path
import copy, csv, json, subprocess, sys
from kicad_native import Sheet, cache, sx, one, children

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-tmag5231-endpoints'
V = P / 'evidence'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
RAIL = 'VO4_1V8_REVIEW'
PART = 'TMAG5231C1GQDBZR'

PARTS = {
    'U5201': ('RETRACTED Hall sensor', {'1': ('VCC','power_in',RAIL),
        '2': ('OUT','output','MOTOR_LIMIT_RETRACTED_N'), '3': ('GND','power_in','GND')}),
    'U5202': ('DEPLOYED Hall sensor', {'1': ('VCC','power_in',RAIL),
        '2': ('OUT','output','MOTOR_LIMIT_DEPLOYED_N'), '3': ('GND','power_in','GND')}),
}
CAPS = [('C5201','100nF BYPASS; MPN TBD',RAIL,'GND'),
        ('C5202','100nF BYPASS; MPN TBD',RAIL,'GND')]
PULLS = [('R5201','100k EXISTING HOST PULL-UP REPRESENTATION','MOTOR_LIMIT_RETRACTED_N',RAIL),
         ('R5202','100k EXISTING HOST PULL-UP REPRESENTATION','MOTOR_LIMIT_DEPLOYED_N',RAIL)]


def sha(p):
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(p, v): p.write_text(json.dumps(v, indent=2)+'\n', encoding='utf8')


def mk_sensor_symbol(libid, mpn):
    pin_defs = [('VCC','power_in','1',-15.24,-5.08,0),
                ('OUT','output','2',15.24,0,180),
                ('GND','power_in','3',-15.24,5.08,0)]
    pin_text=''.join(f'(pin {kind} line (at {x} {y} {angle}) (length 5.08) '
        f'(name "{name}" (effects (font (size 1 1)))) '
        f'(number "{num}" (effects (font (size 1 1)))))' for name,kind,num,x,y,angle in pin_defs)
    name='TMAG5231C1GQDBZR_REVIEW'
    sym=sx.loads(f'''(symbol "{libid}" (pin_names (offset .5)) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 12.7 0) (effects (font (size 1 1))))
      (property "Value" "{mpn}" (at 0 10.16 0) (effects (font (size 1 1))))
      (property "Footprint" "Package_TO_SOT_SMD:SOT-23" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/tmag5231.pdf" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (symbol "{name}_0_1" (rectangle (start -10.16 7.62) (end 10.16 -7.62) (stroke (width 0) (type default)) (fill (type background))))
      (symbol "{name}_1_1" {pin_text}))''')
    cache[libid]=sym
    return sym


def validate(nodes):
    for ref,(role,pins) in PARTS.items():
        for num,(name,kind,net) in pins.items(): assert nodes[ref,num]==net,(ref,num,net,nodes.get((ref,num)))
    for ref,_,a,b in CAPS+PULLS: assert (nodes[ref,'1'],nodes[ref,'2'])==(a,b),(ref,nodes.get((ref,'1')),nodes.get((ref,'2')))
    for pin,net in {'1':RAIL,'2':'GND','3':'MOTOR_LIMIT_DEPLOYED_N','4':'MOTOR_LIMIT_RETRACTED_N'}.items():
        assert nodes['X5201',pin]==net,(pin,nodes.get(('X5201',pin)))


def main():
    P.mkdir(parents=True,exist_ok=True);V.mkdir(exist_ok=True)
    w=Sheet('phase27-tmag5231-endpoints','UNAPPROVED TMAG5231 HALL ENDPOINT STUDY',1)
    lib='TMAG5231Review:'+PART+'_REVIEW'
    local=mk_sensor_symbol(lib,PART);w.libs[lib]=local
    for ref,(role,pins) in PARTS.items():
        x,y=(110.49,86.36) if ref=='U5201' else (228.6,86.36)
        w.component(lib,ref,PART+'\n'+role+' — UNAPPROVED',x,y,{n:v[2] for n,v in pins.items()},
                    footprint='Package_TO_SOT_SMD:SOT-23',mpn=PART,refpos=(x-25.4,y-22.86))
    for i,(ref,val,a,b) in enumerate(CAPS):
        x=110.49+118.11*i
        w.component('Device:C',ref,val,x,143.51,{ '1':a,'2':b},
                    footprint='Capacitor_SMD:C_0603_1608Metric',refpos=(x,153.67))
    for i,(ref,val,a,b) in enumerate(PULLS):
        y=76.2+45.72*i
        w.component('Device:R',ref,val,355.6,y,{'1':a,'2':b},
                    footprint='Resistor_SMD:R_0603_1608Metric',refpos=(365.76,y))
    w.component('Connector_Generic:Conn_01x04','X5201','NONPHYSICAL 4-WIRE REVIEW BOUNDARY',474.98,99.06,
        {'1':RAIL,'2':'GND','3':'MOTOR_LIMIT_DEPLOYED_N','4':'MOTOR_LIMIT_RETRACTED_N'},
        footprint='',refpos=(434.34,76.2))
    # Explicitly mark connector as a non-physical boundary in the native instance.
    for i,item in enumerate(w.objects):
        if '(reference "X5201"' in item:
            # Keep the review boundary in the exported pin/net list, but exclude it from BOM.
            w.objects[i]=item.replace('(in_bom yes)','(in_bom no)')
    # Review rails are boundary-supplied. PWR_FLAGs silence ERC without implying a selected source.
    w.component('power:PWR_FLAG','#FLG5201','PWR_FLAG',400.05,180.34,{'1':RAIL},footprint='')
    w.component('power:PWR_FLAG','#FLG5202','PWR_FLAG',435.61,180.34,{'1':'GND'},footprint='')
    w.text('ISOLATED BENCH REVIEW ONLY — no production or PCB changes. U5201/U5202 are the same exact candidate part.\nTI specifies 1.65–5.5V, push-pull output, omnipolar active-low operation. Run from the proposed VO4 1.8V domain.\nC1/C2 are local 100nF bypass studies; pull-ups represent existing 100k host pulls. Exact passives and land/assembly remain unqualified.',20,220,1.15)
    w.text('POWER-LOSS FAULT: if the sensor or its 1.8V supply is absent, the push-pull output is not fail-safe. Existing 100k pulls can hold its net HIGH, which appears inactive/clear.\nThis sensing is not an independent stop, safety permit, obstruction detector, or latched fault. Open/short wiring and stuck outputs can appear clear.\nNo production connector change is selected. Existing proposed J52 has only two signal pins + GND; it cannot power two off-board Hall sensors. X5201 is a 4-wire NONPHYSICAL interface study (1.8V, GND, two endpoint returns).',20,260,1.15)
    w.text('TIMING / MECHANICS OPEN: datasheet sampling frequency minimum is 136Hz (maximum period 7.35ms). At 12mm/s, sample cadence alone corresponds to 0.0882mm travel; actual peak speed, startup phase, filtering, GPIO processing, driver braking and coast add unknown distance. No measured stopping bound.\nMagnet field/size/placement, motor stray-field immunity, trip/release repeatability, physical fit, reset/brownout and full-stroke operation are unverified. Do not treat a clean ERC as a safe-stop qualification.',20,310,1.15)
    sheet=P/'sensor-review.kicad_sch'
    sheet.write_text(f'(kicad_sch (version 20250114)(generator "eeschema")(uuid "{w.id}")(paper "A2")(title_block(title "UNAPPROVED TMAG5231 endpoint sensor review")(date "2026-10-27")(rev "REVIEW ONLY"))(lib_symbols '+''.join(sx.dumps(x) for x in w.libs.values())+')\n'+'\n'.join(w.objects)+'(embedded_fonts no))\n',encoding='utf8')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text()); project['erc']['erc_exclusions']=[]
    dump(P/'sensor-review.kicad_pro',project)
    disk_symbol=copy.deepcopy(local); disk_symbol[1]=PART+'_REVIEW'
    (P/'sensor-review.kicad_sym').write_text('(kicad_symbol_lib (version 20241229)(generator "popcalc_review") '+sx.dumps(disk_symbol)+' )\n',encoding='utf8')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7)(lib (name "TMAG5231Review")(type "KiCad")(uri "${KIPRJMOD}/sensor-review.kicad_sym")(options "")(descr "Unapproved TMAG5231 sensor review")))\n',encoding='utf8')
    commands=[]
    def run(name,args):
        r=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (V/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf8');commands.append({'name':name,'command':list(map(str,args)),'returncode':r.returncode})
        dump(V/'commands.json',commands);assert r.returncode==0,(name,r.stdout,r.stderr)
    run('netlist',[K,'sch','export','netlist','-o',V/'sensor.net',sheet])
    run('ERC',[K,'sch','erc','--format','json','-o',V/'erc.json',sheet])
    tree=sx.loads((V/'sensor.net').read_text())
    nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1].removeprefix('/') for net in children(one(tree,'nets'),'net') for n in children(net,'node')}
    validate(nodes)
    violations=[v for s in json.loads((V/'erc.json').read_text())['sheets'] for v in s['violations']]
    assert not violations,violations
    with (P/'pin-net-review.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['reference','pin','exported_net']);wr.writerows((r,n,v) for (r,n),v in sorted(nodes.items()) if not r.startswith('#'))
    with (P/'bom-review.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['reference','value','footprint','MPN_or_status'])
        wr.writerow(['U5201/U5202',PART,'Package_TO_SOT_SMD:SOT-23','ACTIVE; exact order code; physical qualification pending'])
        for ref,val,a,b in CAPS:wr.writerow([ref,val,'Capacitor_SMD:C_0603_1608Metric','MPN pending'])
        for ref,val,a,b in PULLS:wr.writerow([ref,val,'Resistor_SMD:R_0603_1608Metric','existing network representation; not selected'])
        wr.writerow(['X5201','NONPHYSICAL 4-wire boundary','','not a connector selection; J52 3-pin insufficient for off-board Hall'])
    dump(V/'audit.json',{'result':'ISOLATED SENSOR CONNECTIVITY AND ERC PASS; STOP FUNCTION UNQUALIFIED',
      'ERC_errors':0,'ERC_warnings':0,'sensor_part':PART,'sensor_count':2,'physical_tested':False,
      'production_or_pcb_changed':False,'minimum_sampling_frequency_hz':136,'maximum_sampling_period_ms':1000/136,
      'travel_at_12mm_per_s_sampling_only_mm':12/136,
      'limitations':['Hall endpoint sensing is not an independent hardware stop or latched safety permit',
       'Sensor power loss can leave a HIGH/inactive indication through the 100k host pull-ups',
       'Existing 3-pin J52 lacks sensor supply conductor for two off-board Hall sensors; X5201 is nonphysical and no connector change is selected',
       'Actual timing, filtering, driver braking/coast, magnet field and positioning, stray motor field, physical fit, reset and brownout remain unverified']})
    print(f'PASS: exact pin/net assertions, ERC 0/0; isolated only; {sheet}')

if __name__=='__main__': main()
