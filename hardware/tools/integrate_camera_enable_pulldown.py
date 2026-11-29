"""Add a default-low camera-enable pulldown; this is not an enable driver."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess

import sexpdata as sx
from phase27_sch_common import ROOT, H, load, save, kids, one, ensure_lib, std_symbol, sha
from phase27_complete_endpoints import Builder, SHEET_UUIDS, netlist_semantics

PCB_SHA='ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
FP='Resistor_SMD:R_0603_1608Metric'
MPN='RC0603FR-0710KL'
URL='https://www.yageogroup.com/component-documentation/download/specsheet/'+MPN


def modify_sheet(path):
    b=Builder('camera_enable_pulldown',path,SHEET_UUIDS['camera'])
    ensure_lib(b.tree,std_symbol('Device:R'))
    refs={str(p[2]) for s in kids(b.tree,'symbol') for p in kids(s,'property') if p[1]=='Reference'}
    assert 'R92' not in refs
    at=(350.52,220.98)
    b.two('Device:R','R92','10k 1% CAMERA ENABLE DEFAULT LOW',FP,at,'CAM_ENABLE_PENDING','GND')
    sym=next(x for x in b.objs if isinstance(x,list) and x and str(x[0])=='symbol' and any(p[1:3]==['Reference','R92'] for p in kids(x,'property')))
    for p in kids(sym,'property'):
        if p[1]=='Datasheet':p[2]=URL
    sym.append(sx.loads(f'(property "MPN" "{MPN}" (at {at[0]} {at[1]} 0) (effects (font (size 1 1)) (hide yes)))'))
    b.note('R92 holds the camera enable line LOW without a host driver.\n'
           'This is not an enable driver: J60 ENABLE is still not controllable.\n'
           'Qualified isolation and rail sequencing remain required before camera use.',(280.67,260.35),'enable-note')
    old={str(one(x,'uuid')[1]) for x in b.tree if isinstance(x,list) and one(x,'uuid')}
    new=[str(one(x,'uuid')[1]) for x in b.objs if one(x,'uuid')]
    assert len(new)==len(set(new)) and old.isdisjoint(new)
    b.tree.extend(b.objs);save(path,b.tree)


def modify_bom(path):
    with path.open(encoding='utf8',newline='') as f:r=csv.DictReader(f);fields,rows=r.fieldnames,list(r)
    assert not any(x['reference']=='R92' for x in rows)
    row={f:'' for f in fields}
    row.update(reference='R92',quantity='1',description='10k 1% camera enable default-low resistor',
               manufacturer_part_number=MPN,footprint=FP,supplier='Yageo / distributor; check stock',
               indicative_unit_price='UNKNOWN',availability='Verify current stock',datasheet=URL,
               verification_status='Default-low resistor only; camera enable driver and power sequencing remain incomplete',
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
    bc,bn=netlist_semantics(before);assert len(bc)==217 and 'R92' not in bc
    modify_sheet(stage/'schematics/camera.kicad_sch')
    for p in ['rev1/bom.csv','docs/prototype-bom.csv']:modify_bom(stage/p)
    run('after-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',after,stage/'popcalc.kicad_sch'])
    ac,an=netlist_semantics(after);assert set(ac)-set(bc)=={'R92'} and all(ac[r]==v for r,v in bc.items())
    old={p:n for n,m in bn.items() for p in m};new={p:n for n,m in an.items() for p in m}
    assert all(new[p]==n for p,n in old.items())
    assert an['/Retractable camera/CAM_ENABLE_PENDING']=={('J60','11'),('R92','1')}
    assert ('R92','2') in an['GND']
    def erc(root,name):
        o=output/(name+'.json');run(name,[cli,'sch','erc','--format','json','-o',o,root]);d=json.loads(o.read_text(encoding='utf8'))
        return Counter(v['severity'] for s in d['sheets'] for v in s['violations'])
    normal=erc(stage/'popcalc.kicad_sch','erc-default');exp=output/'expanded';shutil.copytree(stage,exp)
    prj=exp/'popcalc.kicad_pro';cfg=json.loads(prj.read_text(encoding='utf8'))
    for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:cfg['erc']['rule_severities'][k]='warning'
    prj.write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf8');strict=erc(exp/'popcalc.kicad_sch','erc-expanded')
    assert normal['error']==strict['error']==0 and normal['warning']<=46 and strict['warning']<=46,(normal,strict)
    assert all(sha(p)==h for p,h in before_hash.items()) and sha(pcb)==PCB_SHA
    result=dict(before_components=len(bc),after_components=len(ac),existing_pin_assignments_unchanged=True,
                default_ERC=dict(normal),expanded_ERC=dict(strict),PCB_sha256=PCB_SHA,applied=False,
                limitations=['No camera enable driver','Power sequencing and physical test remain incomplete'])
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
