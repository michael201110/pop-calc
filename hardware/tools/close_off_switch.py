"""Assign a maintained gold-contact regulator-inhibit service switch.

SPDT terminal2 is common; terminal1 grounds it for OFF; terminal3 is unused.
This service override is not a battery disconnect or the side UI power button.
"""
from pathlib import Path
import argparse
import csv
import json
import shutil
import subprocess
import sexpdata as sx
from kicad_native import Sheet

ROOT=Path(__file__).resolve().parents[2]
OUT=Path('D:/popcalc-offload/schematic-footprint-closure-20261026/off-switch')
K=Path.home()/'AppData/Local/Programs/KiCad/10.0/bin'
SOURCE=ROOT/'hardware/schematics/power.kicad_sch'
LAND='Button_Switch_SMD:SW_SPDT_CK_JS102011SAQN'
URL='https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-js-series-datasheet?assetguid=aba42b08-0d2c-423b-813d-a2faa5a3bb14'
tag=lambda n:str(n[0]) if isinstance(n,list) and n else ''
one=lambda n,k:next(v for v in n if tag(v)==k)


def run(label,args):
    p=subprocess.run(list(map(str,args)),cwd=ROOT,capture_output=True,text=True,encoding='utf8',errors='replace')
    (OUT/(label+'.log')).write_text(p.stdout+p.stderr,encoding='utf8')
    assert p.returncode==0,(label,p.stderr)


def nodes(path):
    tree=sx.loads(path.read_text(encoding='utf8'))
    return {(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1]
            for net in one(tree,'nets')[1:] for n in net if tag(n)=='node'}


def main(apply=False):
    OUT.mkdir(parents=True,exist_ok=True)
    boms=[ROOT/'hardware/rev1/bom.csv',ROOT/'hardware/docs/prototype-bom.csv']
    if apply:
        assert not (OUT/'before.net').exists(),'One-shot already attempted; preserve recovery'
        for p in [SOURCE,*boms]:
            d=OUT/'before'/p.relative_to(ROOT);d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,d)
        run('net-before',[K/'kicad-cli.exe','sch','export','netlist','-o',OUT/'before.net',ROOT/'hardware/popcalc.kicad_sch'])
        tree=sx.loads(SOURCE.read_text(encoding='utf8'))
        old=next(n for n in tree if tag(n)=='symbol' and any(tag(p)=='property' and p[1:3]==['Reference','SW53'] for p in n))
        assert one(old,'lib_id')[1]=='Switch:SW_SPST'
        assert next(p for p in old if tag(p)=='property' and p[1]=='Footprint')[2]==''
        old_id=one(old,'uuid')[1]
        removed={'b73b329c-f5ed-584d-8950-ac8124575fb9','f63bf63a-ed4a-59bd-b272-13731aaf5678',
                 '18a62b92-4e5f-5795-9b2b-fc9b5086b2b4','9910d43b-7220-54ef-9199-49d053a976bc'}
        actual={one(n,'uuid')[1] for n in tree if tag(n) in ['wire','label'] and one(n,'uuid')[1] in removed}
        assert actual==removed
        tree=[n for n in tree if n is not old and not (tag(n) in ['wire','label'] and one(n,'uuid')[1] in removed)]
        w=Sheet('power_off_switch_closure','Maintained regulator inhibit',1);w.id=one(tree,'uuid')[1]
        w.component('Switch:SW_SPDT','SW53','JS102011SABN - REGULATOR OFF',452.12,175.26,
                    {'1':'GND','2':'REG_EN','3':None},footprint=LAND,mpn='JS102011SABN',refpos=(435.61,162.56))
        additions=[sx.loads(s) for s in w.objects]
        switch=next(n for n in additions if tag(n)=='symbol');one(switch,'uuid')[1]=old_id
        next(p for p in switch if tag(p)=='property' and p[1]=='Datasheet')[2]=URL
        switch.append(sx.loads('(property "Manufacturer" "Littelfuse / C&K" (at 452.12 175.26 0) (effects (font (size 1 1))) (hide yes))'))
        root_id=one(sx.loads((ROOT/'hardware/popcalc.kicad_sch').read_text(encoding='utf8')),'uuid')[1]
        one(one(one(switch,'instances'),'project'),'path')[1]='/'+root_id+'/'+w.id
        libs=one(tree,'lib_symbols'); assert not any(tag(n)=='symbol' and n[1]=='Switch:SW_SPDT' for n in libs)
        libs.append(w.libs['Switch:SW_SPDT']);tree.extend(additions)
        SOURCE.write_text(sx.dumps(tree)+'\n',encoding='utf8')
        for p in boms:
            with p.open(newline='',encoding='utf8') as f:rows=list(csv.DictReader(f))
            row=next(r for r in rows if r['reference']=='SW53')
            row.update(description='JS102011SABN maintained regulator-inhibit service switch',
                       manufacturer_part_number='JS102011SABN',footprint=LAND,datasheet=URL,
                       verification_status='DESIGN SELECTION:gold SPDT;2common REG_EN,1GND,3NC; shared SAQN package geometry; microamp-contact/fit/assembly qualification pending')
            with p.open('w',newline='',encoding='utf8') as f:
                wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)
    run('net-after',[K/'kicad-cli.exe','sch','export','netlist','-o',OUT/'after.net',ROOT/'hardware/popcalc.kicad_sch'])
    before,after=nodes(OUT/'before.net'),nodes(OUT/'after.net')
    assert set(after)-set(before)=={('SW53','3')}
    assert all(before[k]==after[k] for k in before if k[0]!='SW53')
    assert after['SW53','2']==before['SW53','1']=='/Power/REG_EN'
    assert after['SW53','1']==before['SW53','2']=='GND'
    assert after['SW53','3'].startswith('unconnected-')
    tree=sx.loads((OUT/'after.net').read_text(encoding='utf8'));comps=one(tree,'components')[1:]
    missing=[one(c,'ref')[1] for c in comps if not any(tag(v)=='footprint' and v[1] for v in c)]
    assert not missing,missing
    report=dict(components=len(comps),unassigned_footprints=missing,all_other_pin_nets_preserved=True,
                switch_pins={'1':'GND','2':'/Power/REG_EN','3':'NC'},maintained_OFF=True,
                low_current_contact_qualification_pending=True,battery_isolation=False,physical_tested=False)
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');main(p.parse_args().apply)
