"""Stage partial documented touch-panel connector; optionally apply after checks.

Signal, power, reset and touch support remain incomplete: do not power a panel.
The board, placement, routing and charging hardware are not changed.
"""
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

FP = 'Connector_FFC-FPC:Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal'
PCB_SHA = 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
NETS = ['TOUCH_INT_PENDING', 'TOUCH_SDA_PENDING', 'TOUCH_SCL_PENDING',
        'TOUCH_RESET_PENDING', 'TOUCH_VDD_PENDING', 'LCD_VCI_PENDING', 'LCD_IOVCC_PENDING',
        'GND', 'DSI_DATAP1', 'DSI_DATAN1', 'GND', 'DSI_CLKP', 'DSI_CLKN', 'GND',
        'DSI_DATAP0', 'DSI_DATAN0', 'GND', 'LCD_RESX_PENDING', 'LCD_LED_K_PENDING', 'LCD_LED_A_PENDING']


def refresh_notes(tree):
    notes = kids(tree, 'text')
    for prefix, replacement in [
        ('LANDSCAPE >=3.5 inch; NON-TOUCH Rev1.',
         'LANDSCAPE >=3.5 inch; 7C20 capacitive-touch panel is the engineering target.\n'
         '800x480 after rotation; touch assembly max 92.70 x 56.20 x 5.40 mm.\n'
         'Supplied revision, structural fit, FPC orientation and panel power remain unverified.'),
        ('PROVISIONAL - HOTHMI8N20 endpoint connector NOT wired.',
         'PARTIAL - J61 connects documented DSI lanes and ground only.\n'
         'Touch, VCI, IOVCC, LCD reset and backlight contacts remain unconnected.\n'
         'LCD_3V3 is a precursor domain, NOT a qualified panel/backlight supply.\n'
         'Do not power the panel until these circuits and sequencing are verified.')]:
        matches = [n for n in notes if str(n[1]).startswith(prefix)]
        assert len(matches) == 1, prefix
        matches[0][1] = replacement


def modify_sheet(path):
    b = Builder('touch_connector_partial', path, SHEET_UUIDS['display'])
    lib = 'Connector_Generic_MountingPin:Conn_01x20_MountingPin'
    ensure_lib(b.tree, std_symbol(lib))
    existing = {str(p[2]) for s in kids(b.tree, 'symbol') for p in kids(s, 'property') if p[1] == 'Reference'}
    assert 'J61' not in existing
    at = (139.7, 100.33)
    sym = b.add(lib, 'J61', 'HOTHMI 7C20 TOUCH FPC - CIRCUIT PENDING', FP, at,
                [str(i) for i in range(1, 21)] + ['MP'])
    for prop in kids(sym, 'property'):
        if prop[1] == 'Datasheet':
            prop[2] = 'https://www.hirose.com/en/product/p/CL0586-0524-9-55'
    sym.append(sx.loads('(property "MPN" "FH12-20S-0.5SH(55)" (at 139.7 100.33 0) (effects (font (size 1 1)) (hide yes)))'))
    for i, net in enumerate(NETS, 1):
        b.stub(lib, at, 0, str(i), net, f'J61/p{i}')
    b.nc(lib, at, 0, 'MP', 'J61/mechanical-pad-nc')
    b.note('TOUCH PANEL CONNECTOR: PARTIAL INTERFACE ONLY. DSI lanes and ground connected.\n'
           'Touch, supplies, reset and backlight remain PENDING; DO NOT POWER PANEL.\n'
           'Confirm exact 7C20 revision, contact orientation, fit and mechanical mounting.\n'
           'Mechanical pads MP on connector footprint are not assigned to a signal.', (90, 38), 'J61-warning')
    old = {str(one(x, 'uuid')[1]) for x in b.tree if isinstance(x, list) and one(x, 'uuid')}
    new = [str(one(x, 'uuid')[1]) for x in b.objs if one(x, 'uuid')]
    assert len(new) == len(set(new)) and old.isdisjoint(new)
    b.tree.extend(b.objs)
    refresh_notes(b.tree)
    save(path, b.tree)


def modify_bom(path):
    with path.open(encoding='utf8', newline='') as f:
        r = csv.DictReader(f); fields, rows = r.fieldnames, list(r)
    candidates = [row for row in rows if row['reference'] == 'EXT_LCD_MATE']
    assert len(candidates) == 1 and not any(row['reference'] == 'J61' for row in rows)
    candidates[0].update(reference='J61', quantity='1', description='20-contact 0.5 mm panel FPC connector',
                         manufacturer_part_number='FH12-20S-0.5SH(55)', footprint=FP,
                         supplier='Hirose / DigiKey / Mouser; check current stock', board='main',
                         datasheet='https://www.hirose.com/en/product/p/CL0586-0524-9-55',
                         verification_status='PARTIAL schematic: DSI and ground connected; power, touch, reset and backlight pending; panel revision, contact orientation and fit unverified')
    with path.open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def main(output, apply):
    output.mkdir(parents=True, exist_ok=False)
    cli = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
    pcb = H / 'popcalc.kicad_pcb'
    assert sha(pcb) == PCB_SHA
    changed = [H/'schematics/display.kicad_sch', H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
    original = {p: sha(p) for p in changed}
    staged = output/'project'; staged.mkdir()
    for p in [H/'popcalc.kicad_sch', H/'popcalc.kicad_pro', H/'fp-lib-table', H/'sym-lib-table',
              *sorted((H/'schematics').glob('*.kicad_sch')), *changed[1:]]:
        dst=staged/p.relative_to(H); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p,dst)
    shutil.copytree(H/'libraries', staged/'libraries')

    def run(name, cmd):
        p = subprocess.run([str(x) for x in cmd], cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        (output/(name+'.log')).write_text(p.stdout+p.stderr,encoding='utf8')
        assert p.returncode == 0, (name,p.stdout,p.stderr)

    before=output/'before.net'; after=output/'after.net'
    run('before-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',before,H/'popcalc.kicad_sch'])
    bc,bn=netlist_semantics(before)
    assert len(bc)==209 and 'J61' not in bc
    modify_sheet(staged/'schematics/display.kicad_sch')
    for path in ['rev1/bom.csv','docs/prototype-bom.csv']: modify_bom(staged/path)
    run('after-net',[cli,'sch','export','netlist','--format','kicadsexpr','-o',after,staged/'popcalc.kicad_sch'])
    ac,an=netlist_semantics(after)
    assert set(ac)-set(bc)=={'J61'} and len(ac)==210
    assert all(ac[r]==v for r,v in bc.items()) and ac['J61'][1]==FP
    oldpins={p:n for n,m in bn.items() for p in m}; newpins={p:n for n,m in an.items() for p in m}
    assert all(newpins[p]==n for p,n in oldpins.items())
    assert set(newpins)-set(oldpins)=={('J61',str(i)) for i in range(1,21)} | {('J61','MP')}
    assert newpins['J61','MP'].startswith('unconnected-')
    for i,signal in enumerate(NETS,1):
        n=newpins['J61',str(i)]
        assert (n=='GND' if signal=='GND' else n.endswith('/'+signal)), (i,signal,n)
        if signal.endswith('_PENDING'): assert an[n]=={('J61',str(i))}
    def erc(root,name):
        out=output/(name+'.json');run(name,[cli,'sch','erc','--format','json','-o',out,root])
        report=json.loads(out.read_text(encoding='utf8'));return Counter(v['severity'] for s in report['sheets'] for v in s['violations'])
    normal=erc(staged/'popcalc.kicad_sch','erc-default')
    expanded=output/'expanded';shutil.copytree(staged,expanded)
    prj=expanded/'popcalc.kicad_pro';cfg=json.loads(prj.read_text(encoding='utf8'))
    for key in ['single_global_label','four_way_junction','simulation_model_issue','footprint_filter']:
        cfg['erc']['rule_severities'][key]='warning'
    prj.write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf8')
    strict=erc(expanded/'popcalc.kicad_sch','erc-expanded')
    assert normal['error']==strict['error']==0 and normal['warning']<=94 and strict['warning']<=94, (normal,strict)
    assert all(sha(p)==h for p,h in original.items()) and sha(pcb)==PCB_SHA
    result=dict(before_components=len(bc),after_components=len(ac),existing_pin_assignments_unchanged=True,
                pin_assignments={str(i):newpins['J61',str(i)] for i in range(1,21)},
                default_ERC=dict(normal),expanded_ERC=dict(strict),PCB_sha256=PCB_SHA,applied=False,
                limitations=['Panel revision and contact orientation unconfirmed','Power, touch, reset and backlight unconnected','No panel fit or physical test'])
    if apply:
        backup=output/'before';backup.mkdir()
        for p in changed:
            dst=backup/p.relative_to(H);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
        try:
            for p in changed:shutil.copy2(staged/p.relative_to(H),p)
            assert sha(pcb)==PCB_SHA
        except Exception:
            for p in changed:shutil.copy2(backup/p.relative_to(H),p)
            raise
        result['applied']=True
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--apply',action='store_true')
    a=p.parse_args();main(a.output.resolve(),a.apply)
