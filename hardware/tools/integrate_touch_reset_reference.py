"""Stage the HOTHMI reset RC. This does not power the panel or add GPIO control."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import shutil
import subprocess

import sexpdata as sx
from phase27_sch_common import ROOT, H, kids, one, ensure_lib, std_symbol, save, sha
from phase27_complete_endpoints import Builder, SHEET_UUIDS, netlist_semantics

PCB_SHA = 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
PARTS = [
    ('R93', 'Device:R', '10k 1% RESET PULLUP', 'Resistor_SMD:R_0603_1608Metric',
     'RC0603FR-0710KL', 'https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL',
     (224.79, 220.98), 'LCD_RESX_PENDING', 'LCD_IOVCC_PENDING'),
    ('C54', 'Device:C', '100nF 50V X7R RESET', 'Capacitor_SMD:C_0603_1608Metric',
     'CC0603KRX7R9BB104', 'https://yageogroup.com/download/specsheet/CC0603KRX7R9BB104',
     (266.7, 220.98), 'LCD_RESX_PENDING', 'GND'),
]


def modify_sheet(path):
    b = Builder('touch_reset_reference', path, SHEET_UUIDS['display'])
    for lib in ('Device:R', 'Device:C'):
        ensure_lib(b.tree, std_symbol(lib))
    refs = {str(p[2]) for s in kids(b.tree, 'symbol') for p in kids(s, 'property') if p[1] == 'Reference'}
    assert not ({x[0] for x in PARTS} & refs)
    for ref, lib, value, footprint, mpn, url, at, net1, net2 in PARTS:
        b.two(lib, ref, value, footprint, at, net1, net2)
        sym = next(x for x in reversed(b.objs) if isinstance(x, list) and x and str(x[0]) == 'symbol'
                   and any(p[1:3] == ['Reference', ref] for p in kids(x, 'property')))
        for p in kids(sym, 'property'):
            if p[1] == 'Datasheet':
                p[2] = url
        sym.append(sx.loads(f'(property "MPN" "{mpn}" (at {at[0]} {at[1]} 0) (effects (font (size 1 1)) (hide yes)))'))
    b.note('HOTHMI reference reset RC only: 10k pullup to IOVCC; 100nF to GND.\n'
           'IOVCC remains unpowered. Reset control, power sequencing and timing remain unqualified.',
           (220.98, 245.11), 'touch-reset-note')
    old = {str(one(x, 'uuid')[1]) for x in b.tree if isinstance(x, list) and one(x, 'uuid')}
    new = [str(one(x, 'uuid')[1]) for x in b.objs if one(x, 'uuid')]
    assert len(new) == len(set(new)) and old.isdisjoint(new)
    b.tree.extend(b.objs)
    save(path, b.tree)


def modify_bom(path):
    with path.open(encoding='utf8', newline='') as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    assert not ({x[0] for x in PARTS} & {row['reference'] for row in rows})
    for ref, lib, value, footprint, mpn, url, *_ in PARTS:
        row = {field: '' for field in fields}
        row.update(reference=ref, quantity='1', description=value, manufacturer_part_number=mpn,
                   footprint=footprint, supplier='Yageo; verify stock', indicative_unit_price='UNKNOWN',
                   availability='Verify current stock', datasheet=url,
                   verification_status='HOTHMI reference reset RC; timing and physical testing pending',
                   approved_alternatives='NONE APPROVED', board='main')
        rows.append(row)
    with path.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(output, apply):
    output.mkdir(parents=True, exist_ok=False)
    cli = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
    pcb = H / 'popcalc.kicad_pcb'
    assert sha(pcb) == PCB_SHA
    changed = [H/'schematics/display.kicad_sch', H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
    hashes = {p: sha(p) for p in changed}
    stage = output/'project'
    stage.mkdir()
    for p in [H/'popcalc.kicad_sch', H/'popcalc.kicad_pro', H/'fp-lib-table', H/'sym-lib-table',
              *sorted((H/'schematics').glob('*.kicad_sch')), *changed[1:]]:
        dest = stage/p.relative_to(H)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    shutil.copytree(H/'libraries', stage/'libraries')
    def run(name, command):
        proc = subprocess.run([str(x) for x in command], cwd=ROOT, capture_output=True, text=True,
                              encoding='utf8', errors='replace')
        (output/(name+'.log')).write_text(proc.stdout+proc.stderr, encoding='utf8')
        assert proc.returncode == 0, (name, proc.stdout, proc.stderr)
    before, after = output/'before.net', output/'after.net'
    run('before-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', before, H/'popcalc.kicad_sch'])
    bc, bn = netlist_semantics(before)
    assert len(bc) == 221 and not ({x[0] for x in PARTS} & set(bc))
    modify_sheet(stage/'schematics/display.kicad_sch')
    for p in ['rev1/bom.csv', 'docs/prototype-bom.csv']:
        modify_bom(stage/p)
    run('after-net', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', after, stage/'popcalc.kicad_sch'])
    ac, an = netlist_semantics(after)
    assert set(ac)-set(bc) == {'R93', 'C54'} and all(ac[r] == v for r, v in bc.items())
    old = {p:n for n,m in bn.items() for p in m}
    new = {p:n for n,m in an.items() for p in m}
    assert all(new[p] == n for p,n in old.items())
    assert an['/Display and touch/LCD_RESX_PENDING'] == {('J61','18'), ('R93','1'), ('C54','1')}
    assert an['/Display and touch/LCD_IOVCC_PENDING'] == {('J61','7'), ('C53','1'), ('R93','2')}
    assert ('C54','2') in an['GND']
    def erc(root, name):
        dest = output/(name+'.json')
        run(name, [cli, 'sch', 'erc', '--format', 'json', '-o', dest, root])
        data = json.loads(dest.read_text(encoding='utf8'))
        return Counter(v['severity'] for s in data['sheets'] for v in s['violations'])
    normal = erc(stage/'popcalc.kicad_sch', 'erc-default')
    expanded = output/'expanded'
    shutil.copytree(stage, expanded)
    prj = expanded/'popcalc.kicad_pro'
    cfg = json.loads(prj.read_text(encoding='utf8'))
    for key in ['single_global_label', 'four_way_junction', 'simulation_model_issue', 'footprint_filter']:
        cfg['erc']['rule_severities'][key] = 'warning'
    prj.write_text(json.dumps(cfg, indent=2)+'\n', encoding='utf8')
    strict = erc(expanded/'popcalc.kicad_sch', 'erc-expanded')
    assert normal['error'] == strict['error'] == 0 and normal['warning'] <= 42 and strict['warning'] <= 42
    assert all(sha(p) == h for p,h in hashes.items()) and sha(pcb) == PCB_SHA
    result = dict(before_components=len(bc), after_components=len(ac), unchanged_existing_pin_assignments=True,
                  default_ERC=dict(normal), expanded_ERC=dict(strict), PCB_sha256=PCB_SHA, applied=False,
                  limitations=['IOVCC remains unpowered', 'host reset control, panel timing and physical validation remain open'])
    if apply:
        backup = output/'before'
        backup.mkdir()
        for p in changed:
            dest = backup/p.relative_to(H)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
        try:
            for p in changed:
                shutil.copy2(stage/p.relative_to(H), p)
            assert sha(pcb) == PCB_SHA
        except Exception:
            for p in changed:
                shutil.copy2(backup/p.relative_to(H), p)
            raise
        result['applied'] = True
    (output/'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    main(args.output.resolve(), args.apply)
