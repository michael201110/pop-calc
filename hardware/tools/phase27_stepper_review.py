"""Create/check one isolated STSPIN220 review, never production or PCB layout.

Normal Python builds the native schematic and exports/validates its netlist.
KiCad's Python only loads the referenced land for independent pad checks.
"""
from pathlib import Path
import csv
import hashlib
import json
import math
import subprocess
import sys

H = Path(__file__).resolve().parents[1]
R = H.parent
P = H / 'rev1/proposals/phase27-stepper'
V = P / 'evidence'
K = Path(r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin')
LAND = 'VQFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm'
EXPECTED_NAMES = {'1':'DIR','2':'STCK','3':'OUTA1','4':'SENSEA','5':'OUTA2','6':'VS','7':'GND',
    '8':'OUTB2','9':'SENSEB','10':'OUTB1','11':'REF','12':'TOFF','13':'EN/FLT','14':'STBY/RESET',
    '15':'MODE2','16':'MODE1','17':'EPAD'}
PIN_NETS = {'1':'DRIVER_DIR_3V3_BOUNDARY','2':'DRIVER_STEP_3V3_BOUNDARY','3':'COIL_A1','4':'SENSE_A',
    '5':'COIL_A2','6':'MOTOR_VS_REVIEW','7':'GND','8':'COIL_B2','9':'SENSE_B','10':'COIL_B1',
    '11':'REF_CURRENT_STUDY','12':'TOFF_STUDY','13':'EN_FAULT_OD_INTERLOCK_BOUNDARY',
    '14':'STBY_3V3_PERMIT_BOUNDARY','15':'GND','16':'GND','17':'GND'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(name, data):
    (V / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


def native():
    import pcbnew as pcb
    directory = K.parent / 'share/kicad/footprints/Package_DFN_QFN.pretty'
    fp = pcb.FootprintLoad(str(directory), LAND)
    assert fp is not None
    pads = {x.GetNumber():x for x in fp.Pads() if x.GetNumber()}
    assert set(pads) == set(EXPECTED_NAMES)
    assert pcb.ToMM(pads['17'].GetSize().x) == pcb.ToMM(pads['17'].GetSize().y) == 1.8
    assert pcb.ToMM(pads['1'].GetPosition().x) < 0 and pcb.ToMM(pads['1'].GetPosition().y) < 0
    for a,b in [('1','2'),('2','3'),('3','4')]:
        assert abs(pcb.ToMM(pads[b].GetPosition().y-pads[a].GetPosition().y)-.5) < 1e-7
    dump('native-land.json', dict(status='PASS: native loading, pin coverage and package-compatible pad identity',
        library=LAND, package_body_mm=[3,3], package_height_max_mm=1.0, pitch_mm=.5,
        numbered_pads=17, exposed_ground_land_mm=[1.8,1.8],
        library_file_sha256=sha(directory/(LAND+'.kicad_mod')),
        stencil_and_manufacturing_approval=False, actual_mounted_height_measured=False,
        recommended_land_visual_independent_review_complete=False,
        note='Native library explicitly cites the ST datasheet. Manufacturer drawing is not a stencil release; no PCB is generated.'))


def main():
    from kicad_native import Sheet, library, children, one, tag, sx
    V.mkdir(parents=True, exist_ok=True)
    original = json.loads((H/'validation/phase27-electrical/source-after.json').read_text())
    for name, digest in original.items():
        assert sha(R/name) == digest, 'Production changed; review first: '+name
    names = {str(one(p,'number')[1]):one(p,'name')[1]
        for block in children(library('Driver_Motor:STSPIN220'),'symbol') for p in children(block,'pin')}
    assert names == EXPECTED_NAMES
    w = Sheet('phase27-stepper-review', 'STSPIN220 CANDIDATE - NOT PRODUCTION / NO GPIO ASSIGNMENT', 1)
    w.count=27600
    pins=w.component('Driver_Motor:STSPIN220','U601','STSPIN220 CANDIDATE',203.2,78.74,
        {pin:net for pin,net in PIN_NETS.items() if pin!='17'},
        mpn='STSPIN220',refpos=(190.5,53.34))
    # Join the adjacent exposed-ground leg to the single GND label; two label
    # strings at 2.54 mm spacing otherwise overlap in the native rendering.
    gnd_end=(pins['7'][0],pins['7'][1]+5.08)
    ep_end=(pins['17'][0],pins['17'][1]+5.08)
    w.wire(pins['17'][:2],ep_end);w.wire(ep_end,gnd_end)
    # These are nonphysical boundaries. Translation, power approval, independent
    # timeout/endpoint latch and the selected motor harness are NOT implemented.
    ports=['MOTOR_VS_REVIEW','DRIVER_LOGIC_3V3_REVIEW','DRIVER_STEP_3V3_BOUNDARY',
        'DRIVER_DIR_3V3_BOUNDARY','STBY_3V3_PERMIT_BOUNDARY','EN_FAULT_OD_INTERLOCK_BOUNDARY','GND']
    w.component('Connector_Generic:Conn_01x07','X601','UNIMPLEMENTED HOST / SAFETY / POWER BOUNDARY',66.04,78.74,
        {str(i+1):net for i,net in enumerate(ports)},footprint='',refpos=(66.04,53.34))
    w.component('Connector_Generic:Conn_01x04','X602','UNSELECTED MOTOR HARNESS BOUNDARY',317.5,76.2,
        {'1':'COIL_A1','2':'COIL_A2','3':'COIL_B1','4':'COIL_B2'},footprint='',refpos=(284.48,53.34))
    for i,item in enumerate(w.objects):
        if '(reference "X60' in item:
            w.objects[i]=item.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    rf='Resistor_SMD:R_0603_1608Metric';cf='Capacitor_SMD:C_0603_1608Metric'
    # Initial reduced-current exploration only. Values are not motor ratings and
    # stock/part/accuracy/temperature qualification is explicitly pending.
    parts=[
        ('Device:R','R601','1.50R 1% >=0.1W STUDY',116.84,134.62,{'1':'SENSE_A','2':'GND'},rf),
        ('Device:R','R602','1.50R 1% >=0.1W STUDY',157.48,134.62,{'1':'SENSE_B','2':'GND'},rf),
        ('Device:R','R603','200k 1% CURRENT STUDY',198.12,134.62,{'1':'DRIVER_LOGIC_3V3_REVIEW','2':'REF_CURRENT_STUDY'},rf),
        ('Device:R','R604','10k 1% CURRENT STUDY',238.76,134.62,{'1':'REF_CURRENT_STUDY','2':'GND'},rf),
        ('Device:R','R605','47k TOFF STUDY',279.4,134.62,{'1':'TOFF_STUDY','2':'GND'},rf),
        ('Device:R','R606','1k TOFF RC STUDY',320.04,134.62,{'1':'TOFF_STUDY','2':'TOFF_RC'},rf),
        ('Device:C','C601','22nF TOFF RC STUDY',360.68,134.62,{'1':'TOFF_RC','2':'GND'},cf),
        ('Device:R','R607','18k EN/FAULT PULLUP STUDY',76.2,172.72,{'1':'DRIVER_LOGIC_3V3_REVIEW','2':'EN_FAULT_OD_INTERLOCK_BOUNDARY'},rf),
        ('Device:C','C602','10nF EN/FAULT STUDY',116.84,172.72,{'1':'EN_FAULT_OD_INTERLOCK_BOUNDARY','2':'GND'},cf),
        ('Device:R','R608','100k STBY DEFAULT-OFF STUDY',157.48,172.72,{'1':'STBY_3V3_PERMIT_BOUNDARY','2':'GND'},rf),
        ('Device:C','C603','1nF STBY STUDY',198.12,172.72,{'1':'STBY_3V3_PERMIT_BOUNDARY','2':'GND'},cf),
        ('Device:C','C604','2.2uF >=16V LOCAL STUDY',238.76,172.72,{'1':'MOTOR_VS_REVIEW','2':'GND'},''),
        ('Device:C','C605','22uF >=16V BULK STUDY',279.4,172.72,{'1':'MOTOR_VS_REVIEW','2':'GND'},''),
        ('Device:C','C606','100nF REF FILTER STUDY',320.04,172.72,{'1':'REF_CURRENT_STUDY','2':'GND'},cf),
        ('Device:R','R609','100k STEP IDLE STUDY',360.68,172.72,{'1':'DRIVER_STEP_3V3_BOUNDARY','2':'GND'},rf),
        ('Device:R','R610','100k DIR IDLE STUDY',35.56,172.72,{'1':'DRIVER_DIR_3V3_BOUNDARY','2':'GND'},rf)]
    for lib,ref,value,x,y,nets,fp in parts:
        w.component(lib,ref,value,x,y,nets,footprint=fp,refpos=(x if ref=='R610' else x-16,y-16))
    for i,net in enumerate(['GND','MOTOR_VS_REVIEW','DRIVER_LOGIC_3V3_REVIEW']):
        w.component('power:PWR_FLAG',f'#FLG60{i}','PWR_FLAG',30.48+40.64*i,205.74,{'1':net},footprint='')
    w.text('REVIEW ONLY. No motor, driver, translator, GPIO mapping, safety interlock or rail is approved.\nMODE1/MODE2 grounded: full-step exploration. No automatic homing/holding/back-drive claim.\nSTSPIN220 EN/FAULT is open-drain shared control: NEVER drive HIGH push-pull. STBY held LOW until qualified permit.\n1.8V P4 minimum VOH does not guarantee 1.6V STEP/DIR VIH. X601 needs qualified translation or approved IO-domain policy.\nST EN/FAULT protection can auto-retry: external latched faults, two limits and independent bounded drive remain UNIMPLEMENTED.',25.4,222.25,1.05)
    w.text('R601/R602 1.5R, R603/R604 200k/10k: nominal VREF=3.3/21=0.15714V, Ipeak=104.76mA.\n130mA peak would require0.195V at1.5R; do not change current before motor/load/thermal approval. Offset/tolerance is not fully qualified.\n47k TOFF with parallel1k+22nF series RC follows ST typical topology; actual phase-current waveforms require scope validation.\n2.2uF +22uF local/bulk are reference study values, not verified rail absorption or transient protection.\nPhysical motor/FPC connector pin numbering is UNSELECTED; X602 only defines coil-pair boundary. DESIGN IN PROGRESS.',25.4,255.27,1.0)
    header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Phase27 isolated bipolar stepper proposal") (date "2026-10-24") (rev "approval-study"))'
    (P/'stepper-review.kicad_sch').write_text(header+' (lib_symbols '+''.join(sx.dumps(z) for z in w.libs.values())+')\n'+'\n'.join(w.objects)+' (embedded_fonts no))\n',encoding='utf8')
    project=json.loads((H/'popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    (P/'stepper-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    commands=[]
    def run(label,cmd):
        result=subprocess.run([str(x) for x in cmd],cwd=R,capture_output=True,text=True,encoding='utf8',errors='replace')
        (V/(label+'.log')).write_text(result.stdout+result.stderr,encoding='utf8')
        commands.append(dict(label=label,command=[str(x) for x in cmd],returncode=result.returncode));dump('commands.json',commands)
        assert result.returncode==0,label
    cli=K/'kicad-cli.exe';sheet=P/'stepper-review.kicad_sch'
    run('netlist',[cli,'sch','export','netlist','-o',V/'review.net',sheet])
    run('erc',[cli,'sch','erc','--format','json','-o',V/'erc.json',sheet])
    run('svg',[cli,'sch','export','svg','-o',V/'svg',sheet])
    import pymupdf
    rendered=pymupdf.open(next((V/'svg').glob('*.svg')))
    rendered[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(str(V/'review-render.png'))
    rendered.close()
    run('native',[K/'python.exe',Path(__file__),'--native'])
    root=sx.loads((V/'review.net').read_text(encoding='utf8'))
    nodes={(one(node,'ref')[1],str(one(node,'pin')[1])):one(net,'name')[1]
        for net in one(root,'nets')[1:] for node in net if tag(node)=='node'}
    for pin,net in PIN_NETS.items():assert nodes['U601',pin]=='/'+net
    for ref,pins in {'R601':{'1':'SENSE_A','2':'GND'},'R602':{'1':'SENSE_B','2':'GND'},
        'R605':{'1':'TOFF_STUDY','2':'GND'},'R606':{'1':'TOFF_STUDY','2':'TOFF_RC'},
        'C601':{'1':'TOFF_RC','2':'GND'}}.items():
        for pin,net in pins.items():assert nodes[ref,pin]=='/'+net
    comps={one(c,'ref')[1]:c for c in one(root,'components')[1:]}
    bom=[]
    for ref,c in comps.items():
        if ref.startswith('X'):continue
        bom.append(dict(reference=ref,value=one(c,'value')[1],
            MPN='STSPIN220' if ref=='U601' else 'UNSELECTED',
            footprint=next((v[1] for v in c if tag(v)=='footprint'),''),
            status='ISOLATED PROPOSAL ONLY; no order/integration approval',price='UNKNOWN'))
    with (P/'bom-review.csv').open('w',encoding='utf8',newline='') as output:
        writer=csv.DictWriter(output,fieldnames=list(bom[0]));writer.writeheader();writer.writerows(bom)
    with (P/'pin-net-review.csv').open('w',encoding='utf8',newline='') as output:
        writer=csv.writer(output);writer.writerow(['pin','manufacturer_function','review_net'])
        writer.writerows((pin,EXPECTED_NAMES[pin],PIN_NETS[pin]) for pin in sorted(PIN_NETS,key=int))
    erc=json.loads((V/'erc.json').read_text());violations=[v for s in erc['sheets'] for v in s['violations']]
    for name,digest in original.items():assert sha(R/name)==digest,'Production mutation: '+name
    current=.13;resistance=13.6;inductance=.002;sense=1.5;bulk=22e-6;v=3.3
    energy=2*.5*inductance*current**2
    calculations=dict(example_motor='DM06202R013028 UNAPPROVED',nominal_phase_A=current,
        direct_3V3_resistive_current_A=v/resistance,winding_two_phase_W=2*current**2*resistance,
        sense_two_phase_W=2*current**2*sense,required_reference_at_130mA_V=current*sense,
        study_reference_V=v/21,study_peak_A=v/21/sense,
        magnetic_energy_J=energy,ideal_22uF_full_return_voltage_V=math.sqrt(v*v+2*energy/bulk),
        warning='Sensitivity calculations, not measured currents, current tolerance, transient voltage, safe force or torque qualification.')
    dump('calculations.json',calculations)
    dump('audit.json',dict(result='REVIEW ARTIFACT CHECKS COMPLETE; PRODUCTION INTEGRATION BLOCKED',
        review_parts=len(bom),ERC_errors=sum(v['severity']=='error' for v in violations),
        ERC_warnings=sum(v['severity']=='warning' for v in violations),
        pin_net_assertions=True,symbol_names_equal_manufacturer_review=True,
        native=json.loads((V/'native-land.json').read_text()),production_protected_files=len(original),
        production_unchanged=True,PCB_sha256=sha(H/'popcalc.kicad_pcb'),
        GPIO_assignments_changed=False,physical_tests=False,charging_enabled=False))
    print((V/'audit.json').read_text())


if __name__=='__main__':
    native() if '--native' in sys.argv else main()
