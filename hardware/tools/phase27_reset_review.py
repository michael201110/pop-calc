"""Isolated series-limited P4 reset proposal; never modifies production."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'hardware/rev1/proposals/phase27-reset-contact'
OUT=Path('D:/popcalc-offload/phase27-service-switches/reset-review')
BASE=Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'


def main():
    from kicad_native import Sheet,sx,one,children
    from phase27_service_switch_review import discharge
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    protected=json.loads((BASE/'source-after.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    P.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    w=Sheet('phase27-reset-contact-review','ISOLATED P4 RESET CONTACT CURRENT LIMIT - NOT APPROVED',1)
    w.component('Device:R','R8','10k EXISTING',50.8,50.8,{'1':'SUPPLY_3V3_REVIEW','2':'P4_EN_REVIEW'},footprint='Resistor_SMD:R_0603_1608Metric',refpos=(30.48,30.48))
    w.component('Device:C','C8','1uF EXISTING / EXACT MPN PENDING',111.76,50.8,{'1':'P4_EN_REVIEW','2':'GND'},footprint='Capacitor_SMD:C_0603_1608Metric',refpos=(81.28,30.48))
    w.component('Device:R','R9501','330R 1% PROPOSED / MPN PENDING',180.34,50.8,{'1':'P4_EN_REVIEW','2':'RESET_CONTACT_REVIEW'},footprint='Resistor_SMD:R_0603_1608Metric',refpos=(149.86,30.48))
    w.component('Switch:SW_Push','SW50','EVP0AFB65 CANDIDATE / P4 RESET',251.46,50.8,{'1':'RESET_CONTACT_REVIEW','2':'GND'},footprint='popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm',mpn='EVP0AFB65',refpos=(218.44,30.48))
    w.component('Connector_Generic:Conn_01x03','X9501','NONPHYSICAL MODULE BOUNDARY',111.76,114.3,
                {'1':'SUPPLY_3V3_REVIEW','2':'P4_EN_REVIEW','3':'GND'},footprint='',refpos=(81.28,93.98))
    for i,obj in enumerate(w.objects):
        if '(reference "X9501"' in obj:w.objects[i]=obj.replace('(in_bom yes)','(in_bom no)').replace('(on_board yes)','(on_board no)')
    w.text('PROPOSAL ONLY: place R9501 in the SW50 discharge path; NOT in series with module EN supply.\nC8 remains connected directly between module EN and GND; R8 still supplies the existing startup RC.\nNo production switch assignment, pin change, resistor addition, PCB placement or routing has occurred.',25.4,147.32,1.2)
    w.text('Panasonic contact rating is RESISTIVE: capacitive pulse/bounce still requires manufacturer or physical qualification.\n3.6V/330R(-1%) gives <=11.020mA ideal initial current; exact C8 ESR/ESL, parasitics and module loads are unqualified.\nP4 requires >=1ms continuously below VIL_nRST after discharge, not merely a1ms total button touch.\nDo not confuse50us rail-stabilization time with the1000us reset-low requirement.',25.4,177.8,1.2)
    w.text('MODULE EVIDENCE: V1.1 R46=10k is onGPIO35/P4_BOOT, not P4_EN.\nC6_IO9 maps directly to C6GPIO9; internal weak pull-up is documented, its45k value is TYPICAL only.\nPhysical module/silicon revision, service access, switch pulse rating and power-state/reset behaviour remain open.',25.4,210.82,1.2)
    schematic=P/'reset-contact-review.kicad_sch'
    head=f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "P4 reset contact current-limit proposal") (date "2026-10-25") (rev "UNAPPROVED"))'
    schematic.write_text(head+' (lib_symbols '+''.join(sx.dumps(x) for x in w.libs.values())+')\n'+'\n'.join(w.objects)+' (embedded_fonts no))\n',encoding='utf8')
    project=json.loads((ROOT/'hardware/popcalc.kicad_pro').read_text());project['erc']['erc_exclusions']=[]
    (P/'reset-contact-review.kicad_pro').write_text(json.dumps(project,indent=2),encoding='utf8')
    (P/'fp-lib-table').write_text((ROOT/'hardware/fp-lib-table').read_text().replace('${KIPRJMOD}',(ROOT/'hardware').as_posix()),encoding='utf8')
    commands=[]
    for label,args in [('netlist',['sch','export','netlist','-o',OUT/'review.net',schematic]),
                       ('ERC',['sch','erc','--format','json','-o',OUT/'erc.json',schematic]),
                       ('SVG',['sch','export','svg','-o',OUT/'svg',schematic])]:
        command=[str(K/'kicad-cli.exe')]+list(map(str,args))
        r=subprocess.run(command,capture_output=True,text=True,encoding='utf8',errors='replace')
        (OUT/(label+'.log')).write_text(r.stdout+r.stderr,encoding='utf8')
        commands.append(dict(label=label,command=command,returncode=r.returncode))
        (OUT/'commands.json').write_text(json.dumps(commands,indent=2),encoding='utf8')
        assert r.returncode==0,r.stderr
    tree=sx.loads((OUT/'review.net').read_text())
    nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1] for net in one(tree,'nets')[1:] for n in children(net,'node')}
    # Native PCB netlist intentionally omits the nonphysical boundary connector.
    assert not any(ref=='X9501' for ref,pin in nodes)
    assert nodes['R8','2']==nodes['C8','1']==nodes['R9501','1']
    assert nodes['R9501','2']==nodes['SW50','1']
    assert nodes['SW50','1']!=nodes['C8','1']
    assert nodes['SW50','2']==nodes['C8','2']=='/GND'
    violations=[v for sheet in json.loads((OUT/'erc.json').read_text())['sheets'] for v in sheet['violations']]
    assert not violations,violations
    # Conservative fixed0.625V corresponds to0.25*the2.5V minimum VDD_BAT;
    # electrical-table temperature/supply conditions and actual module remain gates.
    study=discharge(3.6,1e-6,9900,333.3,.625)
    initial_max=3.6/(330*.99)
    result=dict(status='ISOLATED REVIEW ERC/CONNECTIVITY PASS; NOT PRODUCTION APPROVED',
        ERC_errors=0,ERC_warnings=0,nominal_C_F=1e-6,assumed_supply_V=3.6,
        series_resistor_ohm=330,tolerance_fraction=.01,initial_current_max_study_A=initial_max,
        R9501_initial_power_study_W=3.6**2/(330*.99),reset_threshold_study_V=.625,
        RC_study=study,minimum_reset_low_s=.001,
        minimum_press_study_s=study['time_to_target_s']+.001,
        timing_not_a_bounce_or_all_conditions_guarantee=True,
        manufacturer_sources={'module':sha(ROOT/'hardware/datasheets/module-schematic-v1.1.pdf'),
                              'p4_current':sha(ROOT/'hardware/datasheets/esp32-p4-datasheet.pdf'),
                              'p4_legacy':sha(ROOT/'hardware/datasheets/esp32-p4-rev1.3-datasheet.pdf')},
        schematic_sha256=sha(schematic),production_modified=False,physical_tested=False,
        missing=['Exact R9501/C8 selections and pulse/load qualification',
                 'Actual purchased module/silicon identification and EN power-state measurements',
                 'Switch bounce/continuous reset hold and module power-up sequencing',
                 'Service actuator access, height and solder tolerances'])
    assert all(sha(ROOT/p)==h for p,h in protected.items())
    (OUT/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
