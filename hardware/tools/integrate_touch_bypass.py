"""Add manufacturer-reference touch/display bypasses to still-unpowered rails."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import subprocess

import sexpdata as sx
from phase27_sch_common import ROOT, H, kids, one, ensure_lib, std_symbol, save, sha
from phase27_complete_endpoints import Builder, SHEET_UUIDS, netlist_semantics

PCB_SHA='ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
FP='Capacitor_SMD:C_0603_1608Metric'
MPN='CC0603KRX7R9BB104'
URL='https://yageogroup.com/download/specsheet/'+MPN
CAPS=[('C51','TOUCH_VDD_PENDING',(100.33,220.98)),
      ('C52','LCD_VCI_PENDING',(140.97,220.98)),
      ('C53','LCD_IOVCC_PENDING',(180.34,220.98))]


def modify_sheet(path):
    b=Builder('touch_reference_bypass',path,SHEET_UUIDS['display']);ensure_lib(b.tree,std_symbol('Device:C'))
    refs={str(p[2]) for s in kids(b.tree,'symbol') for p in kids(s,'property') if p[1]=='Reference'}
    assert not ({x[0] for x in CAPS}&refs)
    for ref,net,at in CAPS:
        b.two('Device:C',ref,'100nF 50V X7R',FP,at,net,'GND')
        sym=next(x for x in reversed(b.objs) if isinstance(x,list) and x and str(x[0])=='symbol' and any(p[1:3]==['Reference',ref] for p in kids(x,'property')))
        for p in kids(sym,'property'):
            if p[1]=='Datasheet':p[2]=URL
        sym.append(sx.loads(f'(property "MPN" "{MPN}" (at {at[0]} {at[1]} 0) (effects (font (size 1 1)) (hide yes)))'))
    b.note('HOTHMI family reference: 100nF bypass on touch VDD, VCI and IOVCC.\n'
           'These rail nets remain unpowered until panel supply and sequencing are qualified.\n'
           'Confirm exact panel revision, effective capacitance and placement at connector.',(78.74,259.08),'touch-bypass-note')
    old={str(one(x,'uuid')[1]) for x in b.tree if isinstance(x,list) and one(x,'uuid')}
    new=[str(one(x,'uuid')[1]) for x in b.objs if one(x,'uuid')]
    assert len(new)==len(set(new)) and old.isdisjoint(new)
    b.tree.extend(b.objs);save(path,b.tree)


def modify_bom(path):
    with path.open(encoding='utf8',newline='') as f:r=csv.DictReader(f);fields,rows=r.fieldnames,list(r)
    assert not ({x[0] for x in CAPS}&{x['reference'] for x in rows})
    for ref,net,_ in CAPS:
        row={f:'' for f in fields};row.update(reference=ref,quantity='1',description='100nF 50V X7R panel rail bypass '+net,
          manufacturer_part_number=MPN,footprint=FP,supplier='Yageo / DigiKey; check current stock',
          indicative_unit_price='UNKNOWN',availability='Verify current stock',datasheet=URL,
          verification_status='HOTHMI reference nominal value; rail, effective capacitance, layout and physical testing pending',
          approved_alternatives='NONE APPROVED',board='main');rows.append(row)
    with path.open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)


def main(output,apply):
    output.mkdir(parents=True,exist_ok=False)
    cli=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe';pcb=H/'popcalc.kicad_pcb';assert sha(pcb)==PCB_SHA
    changed=[H/'schematics/display.kicad_sch',H/'rev1/bom.csv',H/'docs/prototype-bom.csv'];hashes={p:sha(p) for p in changed}
    stage=output/'project';stage.mkdir()
    for p in [H/'popcalc.kicad_sch',H/'popcalc.kicad_pro',H/'fp-lib-table',H/'sym-lib-table',*sorted((H/'schematics').glob('*.kicad_sch')),*changed[1:]]:
        d=stage/p.relative_to(H);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
    shutil.copytree(H/'libraries',stage/'libraries')
    def run(name,cmd):
        p=subprocess.run([str(x) for x in cmd],cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
        (output/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode==0,(name,p.stdout,p.stderr)
    before=output/'before.net';after=output/'after.net'
    run('before-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',before,H/'popcalc.kicad_sch'])
    bc,bn=netlist_semantics(before);assert len(bc)==218 and not({x[0] for x in CAPS}&set(bc))
    modify_sheet(stage/'schematics/display.kicad_sch')
    for p in ['rev1/bom.csv','docs/prototype-bom.csv']:modify_bom(stage/p)
    run('after-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',after,stage/'popcalc.kicad_sch'])
    ac,an=netlist_semantics(after);assert set(ac)-set(bc)=={x[0] for x in CAPS} and all(ac[r]==v for r,v in bc.items())
    old={p:n for n,m in bn.items() for p in m};new={p:n for n,m in an.items() for p in m}
    assert all(new[p]==n for p,n in old.items())
    for (ref,net,_),pin in zip(CAPS,['5','6','7']):
        assert an['/Display and touch/'+net]=={('J61',pin),(ref,'1')}
        assert (ref,'2') in an['GND'] and ac[ref][1]==FP
    def erc(root,name):
        o=output/(name+'.json');run(name,[cli,'sch','erc','--format','json','-o',o,root]);d=json.loads(o.read_text(encoding='utf8'))
        return Counter(v['severity'] for s in d['sheets'] for v in s['violations'])
    normal=erc(stage/'popcalc.kicad_sch','erc-default');exp=output/'expanded';shutil.copytree(stage,exp)
    prj=exp/'popcalc.kicad_pro';cfg=json.loads(prj.read_text(encoding='utf8'))
    for k in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:cfg['erc']['rule_severities'][k]='warning'
    prj.write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf8');strict=erc(exp/'popcalc.kicad_sch','erc-expanded')
    assert normal['error']==strict['error']==0 and normal['warning']<=45 and strict['warning']<=45,(normal,strict)
    assert all(sha(p)==h for p,h in hashes.items()) and sha(pcb)==PCB_SHA
    result=dict(before_components=len(bc),after_components=len(ac),existing_pin_assignments_unchanged=True,
                default_ERC=dict(normal),expanded_ERC=dict(strict),PCB_sha256=PCB_SHA,applied=False,
                limitations=['touch and LCD rails have no supply','panel revision, layout and physical testing incomplete'])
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
