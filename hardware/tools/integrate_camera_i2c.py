"""Stage a camera I2C buffer and pullups; optionally apply after validation.

SC0023 ENABLE remains disconnected: this does not make the camera operational.
Do not power it before checking rail sequencing, bus loading and module fit.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess

from phase27_sch_common import ROOT, H, load, save, kids, one, ensure_lib, std_symbol, sha
from phase27_complete_endpoints import Builder, SHEET_UUIDS, netlist_semantics

PCB_SHA='ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
PARTS={
 'U8':('TCA9517ADGKR','Package_SO:VSSOP-8_3x3mm_P0.65mm','https://www.ti.com/lit/gpn/tca9517a'),
 'R88':('RC0603FR-072K2L','Resistor_SMD:R_0603_1608Metric','https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-072K2L'),
 'R89':('RC0603FR-072K2L','Resistor_SMD:R_0603_1608Metric','https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-072K2L'),
 'R90':('RC0603FR-072K2L','Resistor_SMD:R_0603_1608Metric','https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-072K2L'),
 'R91':('RC0603FR-072K2L','Resistor_SMD:R_0603_1608Metric','https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-072K2L'),
 'C49':('CC0603KRX7R7BB104','Capacitor_SMD:C_0603_1608Metric','https://www.yageogroup.com/download/specsheet/CC0603KRX7R7BB104'),
 'C50':('CC0603KRX7R7BB104','Capacitor_SMD:C_0603_1608Metric','https://www.yageogroup.com/download/specsheet/CC0603KRX7R7BB104')}


def modify_sheet(path):
    b=Builder('camera_i2c_isolation',path,SHEET_UUIDS['camera'])
    lib='Logic_LevelTranslator:TCA9517ADGK'
    for name in [lib,'Device:R','Device:C']:ensure_lib(b.tree,std_symbol(name))
    refs={str(p[2]) for s in kids(b.tree,'symbol') for p in kids(s,'property') if p[1]=='Reference'}
    assert not (set(PARTS)&refs)
    for old,new in [('CAM_SCL_PENDING','CAM_I2C_SCL'),('CAM_SDA_PENDING','CAM_I2C_SDA')]:
        a=[x for x in kids(b.tree,'label') if x[1]==old];assert len(a)==1;a[0][1]=new
    notes=[x for x in kids(b.tree,'text') if str(x[1]).startswith('SC0023 CAMERA MODULE 2:')]
    assert len(notes)==1
    notes[0][1]=('SC0023 CAMERA MODULE 2: PARTIAL integration.\n'
                 'J60 carries CSI, ground, switched 3.3V and I2C through U8.\n'
                 'Pin 11 ENABLE remains unconnected; no camera operation is claimed.\n'
                 'Do not power before rail/enable sequencing and I2C loading are validated.\n'
                 'Confirm FFC contact orientation, MIPI routing and physical camera fit.')
    at=(152.4,224.79)
    sym=b.add(lib,'U8','TCA9517ADGKR CAMERA I2C BUFFER',PARTS['U8'][1],at,[str(i) for i in range(1,9)])
    for prop in kids(sym,'property'):
        if prop[1]=='Datasheet':prop[2]=PARTS['U8'][2]
    import sexpdata as sx
    sym.append(sx.loads('(property "MPN" "TCA9517ADGKR" (at 152.4 224.79 0) (effects (font (size 1 1)) (hide yes)))'))
    for pin,net in [('1','CAM_3V3'),('2','CAM_I2C_SCL'),('3','CAM_I2C_SDA'),('4','GND'),
                    ('5','+3V3'),('6','CTRL_SDA'),('7','CTRL_SCL'),('8','+3V3')]:
        b.stub(lib,at,0,pin,net,'U8/'+pin)
    items=[('R88','Device:R','2.2k 1%','CAM_3V3','CAM_I2C_SCL',(220.98,220.98)),
           ('R89','Device:R','2.2k 1%','CAM_3V3','CAM_I2C_SDA',(250.19,220.98)),
           ('R90','Device:R','2.2k 1%','+3V3','CTRL_SCL',(280.67,220.98)),
           ('R91','Device:R','2.2k 1%','+3V3','CTRL_SDA',(311.15,220.98)),
           ('C49','Device:C','100nF 16V X7R','CAM_3V3','GND',(220.98,250.19)),
           ('C50','Device:C','100nF 16V X7R','+3V3','GND',(260.35,250.19))]
    for ref,kind,val,a,z,at in items:
        b.two(kind,ref,val,PARTS[ref][1],at,a,z)
        sym=next(x for x in reversed(b.objs) if isinstance(x,list) and x and str(x[0])=='symbol' and any(p[1:3]==['Reference',ref] for p in kids(x,'property')))
        for prop in kids(sym,'property'):
            if prop[1]=='Datasheet':prop[2]=PARTS[ref][2]
        sym.append(sx.loads(f'(property "MPN" "{PARTS[ref][0]}" (at {at[0]} {at[1]} 0) (effects (font (size 1 1)) (hide yes)))'))
    b.note('CAMERA I2C: A side on switched CAM_3V3; B side on host +3V3.\n'
           '2.2k pullups are initial values: validate actual cable/bus capacitance, sinks and touch coexistence.\n'
           'SC0023 ENABLE remains open. Do not power camera until enable and supply sequencing are qualified.',(80,270),'i2c-note')
    old={str(one(x,'uuid')[1]) for x in b.tree if isinstance(x,list) and one(x,'uuid')}
    new=[str(one(x,'uuid')[1]) for x in b.objs if one(x,'uuid')]
    assert len(new)==len(set(new)) and old.isdisjoint(new)
    b.tree.extend(b.objs);save(path,b.tree)


def modify_bom(path):
    with path.open(encoding='utf8',newline='') as f:r=csv.DictReader(f);fields,rows=r.fieldnames,list(r)
    assert not set(PARTS)&{x['reference'] for x in rows}
    for ref,(mpn,fp,url) in PARTS.items():
        row={f:'' for f in fields}
        row.update(reference=ref,quantity='1',description=('Camera I2C dual-supply buffer' if ref=='U8' else
                   '2.2k 1% camera I2C pullup' if ref.startswith('R') else '100nF 16V X7R I2C buffer bypass'),
                   manufacturer_part_number=mpn,footprint=fp,supplier='Manufacturer / distributor; check stock',
                   indicative_unit_price='UNKNOWN',availability='Verify current stock',datasheet=url,
                   verification_status='Schematic candidate; bus capacitance, powered-off behavior and physical test pending',
                   approved_alternatives='NONE APPROVED',board='main')
        rows.append(row)
    with path.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)


def main(output,apply):
    output.mkdir(parents=True,exist_ok=False)
    cli=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe';pcb=H/'popcalc.kicad_pcb';assert sha(pcb)==PCB_SHA
    changed=[H/'schematics/camera.kicad_sch',H/'rev1/bom.csv',H/'docs/prototype-bom.csv'];before_hash={p:sha(p) for p in changed}
    stage=output/'project';stage.mkdir()
    for p in [H/'popcalc.kicad_sch',H/'popcalc.kicad_pro',H/'fp-lib-table',H/'sym-lib-table',*sorted((H/'schematics').glob('*.kicad_sch')),*changed[1:]]:
        d=stage/p.relative_to(H);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
    shutil.copytree(H/'libraries',stage/'libraries')
    def run(name,cmd):
        p=subprocess.run([str(x) for x in cmd],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (output/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode==0,(name,p.stdout,p.stderr)
    before=output/'before.net';after=output/'after.net'
    run('before-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',before,H/'popcalc.kicad_sch'])
    bc,bn=netlist_semantics(before);assert len(bc)==210 and not(set(PARTS)&set(bc))
    modify_sheet(stage/'schematics/camera.kicad_sch')
    for p in ['rev1/bom.csv','docs/prototype-bom.csv']:modify_bom(stage/p)
    run('after-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',after,stage/'popcalc.kicad_sch'])
    ac,an=netlist_semantics(after);assert set(ac)-set(bc)==set(PARTS) and all(ac[r]==v for r,v in bc.items())
    old={p:n for n,m in bn.items() for p in m};new={p:n for n,m in an.items() for p in m}
    assert all(new[p]==n for p,n in old.items() if p not in [('J60','13'),('J60','14')])
    for n,m in {'/Retractable camera/CAM_I2C_SCL':{('J60','13'),('U8','2'),('R88','2')},
                '/Retractable camera/CAM_I2C_SDA':{('J60','14'),('U8','3'),('R89','2')},
                '/CTRL_SCL':{('U1','26'),('U8','7'),('R90','2')},
                '/CTRL_SDA':{('U1','25'),('U8','6'),('R91','2')}}.items():assert an[n]==m,(n,an[n])
    assert {('U8','1'),('R88','1'),('R89','1'),('C49','1')}<=an['/Retractable camera/CAM_3V3']
    assert {('U8','5'),('U8','8'),('R90','1'),('R91','1'),('C50','1')}<=an['+3V3']
    assert {('U8','4'),('C49','2'),('C50','2')}<=an['GND']
    assert an['/Retractable camera/CAM_ENABLE_PENDING']=={('J60','11')}
    def erc(root,name):
        o=output/(name+'.json');run(name,[cli,'sch','erc','--format','json','-o',o,root]);d=json.loads(o.read_text(encoding='utf8'))
        return Counter(v['severity'] for s in d['sheets'] for v in s['violations'])
    normal=erc(stage/'popcalc.kicad_sch','erc-default');exp=output/'expanded';shutil.copytree(stage,exp)
    prj=exp/'popcalc.kicad_pro';cfg=json.loads(prj.read_text(encoding='utf8'))
    for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:cfg['erc']['rule_severities'][k]='warning'
    prj.write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf8');strict=erc(exp/'popcalc.kicad_sch','erc-expanded')
    assert normal['error']==strict['error']==0 and normal['warning']<=62 and strict['warning']<=62,(normal,strict)
    assert all(sha(p)==h for p,h in before_hash.items()) and sha(pcb)==PCB_SHA
    result=dict(before_components=len(bc),after_components=len(ac),existing_pin_changes=['J60.13','J60.14'],
                default_ERC=dict(normal),expanded_ERC=dict(strict),PCB_sha256=PCB_SHA,applied=False,
                limitations=['camera enable not connected','pullups require capacitance/sink validation','camera power, fit and physical tests incomplete'])
    if apply:
        backup=output/'before';backup.mkdir()
        for p in changed:
            d=backup/p.relative_to(H);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
        try:
            for p in changed:shutil.copy2(stage/p.relative_to(H),p)
            assert sha(pcb)==PCB_SHA
        except Exception:
            for p in changed:shutil.copy2(backup/p.relative_to(H),p)
            raise
        result['applied']=True
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args();main(a.output.resolve(),a.apply)
