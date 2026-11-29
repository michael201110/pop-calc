"""Audit the current production schematic and footprint handoff, without PCB edits.

Reports electrical, BOM and native-footprint evidence separately. A green ERC
or complete footprint census never grants manufacturing/functional closure.
Use a fresh --output directory (prefer D: to conserve system disk space).
"""
import argparse
import collections
import csv
import json
from pathlib import Path
import shutil
import subprocess

from phase27_sch_common import ROOT, H, settings, sha, load, one, kids, erc_summary
from phase27_complete_endpoints import netlist_semantics


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    cli = settings()/'kicad-cli.exe'
    protected = [H/'popcalc.kicad_sch', H/'popcalc.kicad_pro', H/'popcalc.kicad_pcb',
                 H/'libraries/symbols/popcalc.kicad_sym', *sorted((H/'schematics').glob('*.kicad_sch')),
                 H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
    before = {str(p.relative_to(ROOT)):sha(p) for p in protected}
    commands = []

    def run(label, args):
        commands.append(dict(label=label, command=[str(x) for x in args]))
        r = subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (output/(label+'.log')).write_text(r.stdout+r.stderr,encoding='utf8')
        assert r.returncode == 0, (label,r.stdout,r.stderr)

    run('netlist',[cli,'sch','export','netlist','--format','kicadsexpr','-o',output/'production.net',H/'popcalc.kicad_sch'])
    run('erc-default',[cli,'sch','erc','--format','json','-o',output/'erc-default.json',H/'popcalc.kicad_sch'])
    expanded=output/'expanded';expanded.mkdir()
    for p in [H/'popcalc.kicad_sch',H/'popcalc.kicad_pro',*sorted((H/'schematics').glob('*.kicad_sch'))]:
        dest=expanded/p.relative_to(H);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    for name in ['sym-lib-table','fp-lib-table']:
        (expanded/name).write_text((H/name).read_text(encoding='utf8').replace('${KIPRJMOD}',H.as_posix()),encoding='utf8')
    project=json.loads((expanded/'popcalc.kicad_pro').read_text(encoding='utf8'))
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        project['erc']['rule_severities'][key]='warning'
    (expanded/'popcalc.kicad_pro').write_text(json.dumps(project,indent=2)+'\n',encoding='utf8')
    run('erc-expanded',[cli,'sch','erc','--format','json','-o',output/'erc-expanded.json',expanded/'popcalc.kicad_sch'])
    components,nets=netlist_semantics(output/'production.net')
    assert len(components)==246, ('unexpected source census after exam-sense removal',len(components))

    # Camera
    assert components['J60'][1]=='Connector_popcalc:Amphenol_SFW15R_1x15_P1.00mm_Horizontal'
    for pin,net in [('2','/CSI_DATAN0'),('3','/CSI_DATAP0'),('5','/CSI_DATAN1'),
                    ('6','/CSI_DATAP1'),('8','/CSI_CLKN'),('9','/CSI_CLKP')]:
        assert ('J60',pin) in nets[net], (pin,net)
    for pin in ['1','4','7','10']: assert ('J60',pin) in nets['GND']
    assert ('J60','15') in nets['/Retractable camera/CAM_3V3']
    assert nets['/Retractable camera/CAM_ENABLE']=={('J60','11'),('R92','1'),('C55','1')}
    assert ('R92','2') in nets['/Retractable camera/CAM_3V3']
    assert ('C55','2') in nets['GND']
    assert nets['/Retractable camera/CAM_I2C_SCL']=={('J60','13'),('U8','2'),('R88','2')}
    assert nets['/Retractable camera/CAM_I2C_SDA']=={('J60','14'),('U8','3'),('R89','2')}
    assert nets['/CTRL_SCL']=={('U1','26'),('U8','7'),('R90','2'),('J62','3')}
    assert nets['/CTRL_SDA']=={('U1','25'),('U8','6'),('R91','2'),('J62','4')}
    assert {('U8','1'),('R88','1'),('R89','1'),('C49','1')} <= nets['/Retractable camera/CAM_3V3']
    assert {('U8','5'),('U8','8'),('R90','1'),('R91','1'),('C50','1')} <= nets['+3V3']
    assert {('U8','4'),('C49','2'),('C50','2')} <= nets['GND']

    # Display and touch
    assert components['J61'][1]=='Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal'
    for pin,net in [('13','/DSI_DATAP0'),('14','/DSI_DATAN0'),('16','/DSI_DATAP1'),
                    ('17','/DSI_DATAN1'),('19','/DSI_CLKP'),('20','/DSI_CLKN')]:
        assert ('J61',pin) in nets[net], (pin,net)
    for pin in ['4','12','15','18','21','22','23','24','25','26','27','32','34','35']:
        assert ('J61',pin) in nets['GND'], pin
    assert nets['/Display and touch/LCD_LED_K']=={('J61','1'),('R94','1'),('U9','3')}
    assert nets['/Display and touch/LCD_LED_A']=={('J61','2'),('C59','1'),('D51','1')}
    assert nets['/Display and touch/LCD_TFT_VDD']=={('J61','5'),('J61','33'),('C52','1'),('C53','1'),('C57','1'),('R93','2'),('U7','2')}
    assert nets['/LCD_RESET_N']=={('J61','29'),('J62','6'),('R93','1'),('C54','1'),('U1','59')}
    assert nets['/LCD_BL_PWM']=={('R95','1'),('U1','60'),('U9','4')}
    assert ('U7','3') in nets['/Display and touch/LCD_3V3']
    assert ('U7','1') in nets['GND']
    assert nets['/Display and touch/BL_SW']=={('D51','2'),('L2','2'),('U9','1')}
    assert ('U9','5') in nets['/SYS_RAW']
    assert ('U9','2') in nets['GND']
    assert nets['/SYS_RAW'] >= {('L2','1'),('C58','1'),('C60','1'),('U10','3')}
    assert nets['/Display and touch/LCD_3V3'] >= {('C56','1'),('U7','3'),('U6','6')}
    assert nets['GND'] >= {('C56','2'),('C57','2'),('C58','2'),('C59','2'),('R94','2'),('R95','2')}

    assert nets['+3V3'] >= {('J62','1'),('C51','1')}
    assert nets['GND'] >= {('J62','2'),('C51','2')}
    assert nets['/CTRL_SCL'] >= {('J62','3')}
    assert nets['/CTRL_SDA'] >= {('J62','4')}
    assert nets['/LCD_RESET_N'] >= {('J62','6')}
    assert nets['unconnected-(J62-Pin_5-Pad5)']=={('J62','5')}
    assert components['J62'][1]=='popcalc:Molex_52271-0679_1x06-1MP_P1.00mm_Horizontal'

    # Motor
    assert components['J63'][1]=='Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal'
    assert nets['/Motor drive/MOTOR_A']=={('J63','1'),('U11','2')}
    assert nets['/Motor drive/MOTOR_B']=={('J63','2'),('U11','3')}
    assert nets['/Motor drive/MOTOR_3V0']=={('C61','1'),('C62','1'),('C64','1'),('U10','2'),('U11','1'),('U11','7')}
    assert nets['/SYS_RAW'] >= {('C60','1'),('U10','3')}
    assert ('U10','1') in nets['GND']
    assert nets['/MOTOR_IN1']=={('U1','53'),('U11','6')}
    assert nets['/MOTOR_IN2']=={('U1','54'),('U11','5')}
    assert nets['/MOTOR_ENDSTOP_N']=={('D52','2'),('D53','2'),('R96','2'),('U1','76')}
    assert nets['/Motor drive/MOTOR_LIMIT_RETRACTED_N']=={('D52','1'),('U12','2')}
    assert nets['/Motor drive/MOTOR_LIMIT_DEPLOYED_N']=={('D53','1'),('U13','2')}
    assert nets['+3V3'] >= {('U11','8'),('U12','1'),('U13','1'),('R96','1')}
    assert nets['GND'] >= {('U11','4'),('U11','9'),('U12','3'),('U13','3')}
    assert nets['+3V3'] >= {('C63','1'),('C65','1'),('C66','1')}
    assert nets['GND'] >= {('C63','2'),('C65','2'),('C66','2')}
    assert nets['/SYS_RAW'] >= {('C58','1'),('L2','1')}
    assert nets['/Display and touch/BL_SW'] >= {('D51','2'),('L2','2'),('U9','1')}

    # Existing side-button, exam and RF endpoints
    assert nets['/Processor/SIDE_POWER_REQUEST_N']=={('U1','63'),('R86','2'),('C48','1'),('SW54','1')}
    assert nets['/Processor/BUTTON_TO_R87']=={('SW54','2'),('R87','1')}
    assert {('C48','2'),('R87','2')} <= nets['GND']
    assert ('R86','1') in nets['+3V3']
    assert components['SW54'][1]=='popcalc:SW_Omron_B3U-3000P_0.8x1.7'
    assert nets['/Processor/RF_ANT_50R']=={('U1','2'),('J59','1')}
    assert nets['/EXAM_LED_EN']=={('R11','1'),('U1','78')}
    assert nets['/Exam mode/EXAM_LED_A']=={('D50','2'),('R11','2')}
    assert nets['unconnected-(U1C-GPIO52-Pad80)']=={('U1','80')}
    inventory=[]
    for ref,(value,fp) in sorted(components.items()):
        assert fp, ('missing footprint',ref)
        library,name=fp.split(':',1)
        directory=(H/'libraries/footprints/popcalc.pretty' if library in ('popcalc','Connector_popcalc')
                   else settings().parent/'share/kicad/footprints'/(library+'.pretty'))
        inventory.append(dict(reference=ref,value=value,footprint=fp,path=str(directory/(name+'.kicad_mod')),
                              pins=sorted({p for pins in nets.values() for r,p in pins if r==ref})))
    inv=output/'footprint-inventory.json';inv.write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf8')
    run('native-footprints',[settings()/'python.exe',H/'tools/validate_endpoint_review.py','--native',inv,output/'native-footprints.json'])
    source_fields={}
    for c in kids(one(load(output/'production.net'),'components'),'comp'):
        source_fields[str(one(c,'ref')[1])]={str(one(f,'name')[1]):str(f[2]) if len(f)>2 else ''
                                          for f in kids(one(c,'fields') or [],'field')}
    bom_results=[]
    for path in [H/'rev1/bom.csv',H/'docs/prototype-bom.csv']:
        rows=list(csv.DictReader(path.open(encoding='utf8',newline='')))
        byref={r['reference']:r for r in rows}
        assert len(rows)==len(byref) and set(components)<=set(byref)
        for ref,(_value,fp) in components.items():
            assert byref[ref]['footprint']==fp and byref[ref]['quantity']=='1' and byref[ref]['board']=='main',ref
        differences=[dict(reference=ref,schematic=source_fields[ref].get('MPN',''),bom=byref[ref]['manufacturer_part_number'])
                     for ref in components if source_fields[ref].get('MPN','')!=byref[ref]['manufacturer_part_number']
                     and not ref.startswith('TP')]
        bom_results.append(dict(path=str(path.relative_to(ROOT)),rows=len(rows),physical_refs=len(components),
                                assembly_rows=sorted(set(byref)-set(components)),MPN_metadata_differences=differences))
    assert bom_results[0]['MPN_metadata_differences']==bom_results[1]['MPN_metadata_differences']
    run('drc',[cli,'pcb','drc','--format','json','--schematic-parity','-o',output/'drc.json',H/'popcalc.kicad_pcb'])
    d=json.loads((output/'drc.json').read_text(encoding='utf8'))
    after={str(p.relative_to(ROOT)):sha(p) for p in protected}
    assert before==after, 'audit mutated production files'
    erc={name:erc_summary(output/('erc-'+name+'.json')) for name in ['default','expanded']}
    assert all(x[0]['error']==0 for x in erc.values()),erc
    result=dict(components=len(components),footprints_assigned=len(inventory),native_pad_mapping_checked=len(inventory),
                pin_memberships=sum(len(p) for p in nets.values()),nets=len(nets),ERC=erc,BOM=bom_results,
                DRC=dict(manufacturing_violations=len(d['violations']),
                         types=dict(collections.Counter(x['type'] for x in d['violations'])),
                         unconnected_items=len(d['unconnected_items']),schematic_parity_findings=len(d['schematic_parity'])),
                production_source_hashes_unchanged=after,PCB_modified=False,charging_enabled=False,
                functional_schematic_complete=True,manufacturing_ready=False,commands=commands)
    (output/'results.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['BOM','commands','production_source_hashes_unchanged']},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output.resolve())
