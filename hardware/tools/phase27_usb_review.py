"""Build and validate an isolated connector proposal; never save a PCB.

Run with normal Python. The --native subcommand uses KiCad's Python.
"""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys

H = Path(__file__).resolve().parents[1]
R = H.parent
P = H / 'rev1/proposals/phase27-usb'
V = P / 'evidence'
K = Path(r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin')
LAND = 'USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
PIN_NETS = {
    'A1':'GND','A12':'GND','B1':'GND','B12':'GND','SH':'GND',
    'A4':'USB_VBUS','A9':'USB_VBUS','B4':'USB_VBUS','B9':'USB_VBUS',
    'A5':'USB_CC1','B5':'USB_CC2','A6':'USB_FS_DP','B6':'USB_FS_DP',
    'A7':'USB_FS_DM','B7':'USB_FS_DM','A8':None,'B8':None}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def dump(name, value):
    (V / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def native():
    import pcbnew as pcb
    folder = K.parent / 'share/kicad/footprints/Connector_USB.pretty'
    fp = pcb.FootprintLoad(str(folder), LAND)
    assert fp is not None
    numbered = [p for p in fp.Pads() if p.GetNumber()]
    pads = {p.GetNumber():p for p in numbered}
    assert set(pads) == set(PIN_NETS)
    assert len([p for p in numbered if p.GetNumber() == 'SH']) == 4
    def mm(v): return round(pcb.ToMM(v), 6)
    # Manufacturer B4 drawing, recommended component-side land. Four paired
    # VBUS/GND contacts intentionally share four physical solder lands.
    expected_x = {'A1':-3.2,'B12':-3.2,'A4':-2.4,'B9':-2.4,
        'B8':-1.75,'A5':-1.25,'B7':-.75,'A6':-.25,
        'A7':.25,'B6':.75,'A8':1.25,'B5':1.75,
        'B4':2.4,'A9':2.4,'B1':3.2,'A12':3.2}
    for pin,x in expected_x.items():
        pad=pads[pin]
        assert mm(pad.GetPosition().x) == x
        assert mm(pad.GetPosition().y) == -3.68
        assert mm(pad.GetSize().x) == (.6 if pin in ['A1','B12','A4','B9','B4','A9','B1','A12'] else .3)
        assert mm(pad.GetSize().y) == 1.15
    pegs=[p for p in fp.Pads() if not p.GetNumber()]
    assert len(pegs)==2
    assert sorted(mm(p.GetPosition().x) for p in pegs)==[-2.89,2.89]
    assert all(mm(p.GetDrillSize().x)==.65 for p in pegs)
    shells=[p for p in numbered if p.GetNumber()=='SH']
    assert sorted(mm(p.GetPosition().x) for p in shells)==[-4.32,-4.32,4.32,4.32]
    assert sorted((mm(p.GetDrillSize().x),mm(p.GetDrillSize().y)) for p in shells)==[(.6,1.4),(.6,1.4),(.6,1.7),(.6,1.7)]
    dump('native-land.json',dict(result='PASS: native load and manufacturer-derived contact/land checks',
        footprint='Connector_USB:'+LAND,footprint_sha256=sha(folder/(LAND+'.kicad_mod')),
        symbol_terminals=17,numbered_pad_instances=len(numbered),physical_signal_solder_lands=12,
        through_hole_shell_stakes=4,nonplated_locator_holes=2,
        drawing_revision='B4 18/12/23, obtained from GCT official URL',
        body_width_mm=8.94,body_length_mm=7.35,profile_above_pcb_mm=3.31,
        nominal_mating_axis_above_pcb_mm=1.73,stake_length_mm=.95,stake_tolerance_mm=.15,
        fabrication_stencil_release=False,exact_Fusion_fit_verified=False,
        warning='Footprint is an isolated assignment proposal. No PCB created or modified.'))


def main():
    from kicad_native import Sheet, one, children, tag, sx
    V.mkdir(parents=True, exist_ok=True)
    reference=H/('validation/phase27-current' if '--current' in sys.argv else 'validation/phase27-electrical')
    protected=json.loads((reference/'source-after.json').read_text())
    for name,digest in protected.items():assert sha(R/name)==digest, 'Production changed: '+name
    source=sx.loads((reference/'production.net').read_text(encoding='utf8'))
    source_nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1]
        for net in one(source,'nets')[1:] for n in children(net,'node')}
    for pin,net in PIN_NETS.items():
        current=source_nodes['J1',pin]
        assert current.split('/')[-1]==net if net else current.startswith('unconnected-')
    w=Sheet('phase27-usb-review','USB4105-GF-A EXACT CANDIDATE - NOT PRODUCTION',1)
    w.count=27700
    w.component('Connector:USB_C_Receptacle_USB2.0_16P','J701','USB4105-GF-A CANDIDATE',76.2,76.2,PIN_NETS,
        footprint='Connector_USB:'+LAND,mpn='USB4105-GF-A',refpos=(43.18,40.64))
    w.component('Power_Protection:USBLC6-2SC6','U701','USBLC6-2SC6 existing U3 topology',203.2,76.2,
        {'1':'USB_FS_DP','6':'USB_FS_DP','3':'USB_FS_DM','4':'USB_FS_DM','2':'GND','5':'USB_VBUS'},
        mpn='USBLC6-2SC6',refpos=(175.26,50.8))
    w.component('Connector_Generic:Conn_01x04','X701','EXISTING POWER / USB-FS BOUNDARY',322.58,76.2,
        {'1':'USB_VBUS','2':'GND','3':'USB_FS_DP','4':'USB_FS_DM'},footprint='',refpos=(274.32,50.8))
    for i,item in enumerate(w.objects):
        if '(reference "X701"' in item:w.objects[i]=item.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    for ref,x,net in [('R701',76.2,'USB_CC1'),('R702',142.24,'USB_CC2')]:
        w.component('Device:R',ref,'5.1k 1% existing Rd',x,139.7,{'1':net,'2':'GND'},
            footprint='Resistor_SMD:R_0603_1608Metric',refpos=(x-20.32,121.92))
    w.component('Device:C','C701','100nF 10V existing C7',213.36,139.7,{'1':'USB_VBUS','2':'GND'},
        footprint='Capacitor_SMD:C_0603_1608Metric',refpos=(193.04,121.92))
    for i,net in enumerate(['GND','USB_VBUS']):
        w.component('power:PWR_FLAG',f'#FLG70{i}','PWR_FLAG',274.32+45.72*i,139.7,{'1':net},footprint='')
    w.text('ISOLATED CANDIDATE ONLY. No production schematic, PCB, component placement, routing or enclosure changed.\nJ701 maps one-for-one to current J1: P4 module pad50/GPIO24 D-, pad51/GPIO25 D+. USB2 device/sink; no PD/host upgrade.\nA8/B8 SBU unused and explicitly NC. Shell remains current GND topology, not a newly approved chassis-bond policy.\nIndependent CC1/CC2 Rd retained. Connector 5A/48V capability is NOT permission for system current, voltage or charging.\nX701 is a nonphysical audit boundary. Existing charger input capacitance/power path are outside this isolated sheet.',25.4,177.8,1.05)
    w.text('Exact candidate USB4105-GF-A: Gold Flash, tape/reel, UNSUFFIXED 0.95 +/-0.15mm stakes. Do not substitute -060/-120 silently.\nB4 manufacturer drawing: profile3.31, body8.94 x7.35, mating axis PCB+1.73mm. Component-side land orientation verified.\nCurrent native v9 CAD reserves centre X74.5mm; nominal PCB mounting plane6.6mm -> mating axis8.33mm.\nA rear opening cut and connector/plug bounding studies exist; these are NOT a verified exact STEP or physical plug fit.\nProduction J1 assignment/placement remain pending. Review actual mating cable, shell stakes and tolerances. Charging JP1 remains OPEN.',25.4,218.44,1.05)
    header=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Phase27 isolated USB-C connector review") (date "2026-10-24") (rev "candidate-only")))'
    # Drop the final header close while appending native sheet contents.
    header=header[:-1]
    (P/'usb-connector-review.kicad_sch').write_text(header+' (lib_symbols '+''.join(sx.dumps(z) for z in w.libs.values())+')\n'+'\n'.join(w.objects)+' (embedded_fonts no))\n',encoding='utf8')
    project=json.loads((H/'popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    (P/'usb-connector-review.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    commands=[]
    def run(name,args):
        result=subprocess.run([str(x) for x in args],cwd=R,capture_output=True,text=True,encoding='utf8',errors='replace')
        (V/(name+'.log')).write_text(result.stdout+result.stderr,encoding='utf8')
        commands.append(dict(name=name,command=[str(x) for x in args],returncode=result.returncode));dump('commands.json',commands)
        assert result.returncode==0,name
    cli=K/'kicad-cli.exe';sheet=P/'usb-connector-review.kicad_sch'
    run('netlist',[cli,'sch','export','netlist','-o',V/'review.net',sheet])
    run('erc',[cli,'sch','erc','--format','json','-o',V/'erc.json',sheet])
    run('svg',[cli,'sch','export','svg','-o',V/'svg',sheet])
    run('native',[K/'python.exe',Path(__file__),'--native'])
    root=sx.loads((V/'review.net').read_text(encoding='utf8'))
    nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1]
        for net in one(root,'nets')[1:] for n in children(net,'node')}
    for pin,net in PIN_NETS.items():
        actual=nodes['J701',pin]
        assert actual=='/'+net if net else actual.startswith('unconnected-')
    with (P/'pin-net-review.csv').open('w',newline='',encoding='utf8') as out:
        writer=csv.writer(out);writer.writerow(['candidate_terminal','current_J1_net','review_net','approval'])
        writer.writerows((pin,source_nodes['J1',pin],nodes['J701',pin],'NOT INTEGRATED') for pin in PIN_NETS)
    with (P/'bom-review.csv').open('w',newline='',encoding='utf8') as out:
        writer=csv.writer(out);writer.writerow(['review_ref','production_ref','MPN','value','footprint','quantity','unit_GBP_ex_VAT','status'])
        for ref,prod,mpn,value,fp,price in [
            ('J701','J1','USB4105-GF-A','USB2 top mount 0.95mm stakes','Connector_USB:'+LAND,'0.60'),
            ('U701','U3','USBLC6-2SC6','Existing protection','Package_TO_SOT_SMD:SOT-23-6','UNKNOWN'),
            ('R701','R6','UNSELECTED','5.1k 1% Rd','Resistor_SMD:R_0603_1608Metric','UNKNOWN'),
            ('R702','R7','UNSELECTED','5.1k 1% Rd','Resistor_SMD:R_0603_1608Metric','UNKNOWN'),
            ('C701','C7','UNSELECTED','100nF 10V','Capacitor_SMD:C_0603_1608Metric','UNKNOWN')]:
            writer.writerow([ref,prod,mpn,value,fp,1,price,'CANDIDATE ONLY; J1 still unassigned in production'])
    erc=json.loads((V/'erc.json').read_text());violations=[v for s in erc['sheets'] for v in s['violations']]
    import pymupdf
    doc=pymupdf.open(next((V/'svg').glob('*.svg')));doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(str(V/'review-render.png'));doc.close()
    for name,digest in protected.items():assert sha(R/name)==digest, 'Production mutation: '+name
    dump('audit.json',dict(result='ISOLATED PROPOSAL; MECHANICAL FIT AND APPROVAL PENDING',
        ERC_errors=sum(v['severity']=='error' for v in violations),ERC_warnings=sum(v['severity']=='warning' for v in violations),
        J1_terminal_net_comparisons=17,pin_net_checks=True,native_land_checks=True,
        protected_production_files=len(protected),production_unchanged=True,
        electrical_reference=str(reference.relative_to(R)),
        PCB_sha256_before=protected['hardware/popcalc.kicad_pcb'],PCB_sha256_after=sha(H/'popcalc.kicad_pcb'),
        production_connector_assigned=False,charging_enabled=False,physical_testing=False))
    print((V/'audit.json').read_text())


if __name__=='__main__':
    native() if '--native' in sys.argv else main()
