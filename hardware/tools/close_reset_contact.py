"""Implement bounded P4 reset-contact discharge; preserve module startup RC.

Uses the existing Phase27 reset topology with an exact 330-ohm resistor.
No charging, GPIO allocation, placement, routing or firmware change.
"""
from pathlib import Path
import argparse
import copy
import csv
import json
import shutil
import subprocess
import sexpdata as sx
from kicad_native import Sheet

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/schematic-footprint-closure-20261026/reset')
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
SOURCE = ROOT / 'hardware/schematics/debug.kicad_sch'
MPN = 'RC0603FR-07330RL'
URL = 'https://www.yageogroup.com/component-documentation/download/specsheet/' + MPN
LAND = 'popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm'
tag = lambda n: str(n[0]) if isinstance(n, list) and n else ''
one = lambda n, k: next(v for v in n if tag(v) == k)


def command(label, args):
    p = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
    (OUT / (label + '.log')).write_text(p.stdout + p.stderr, encoding='utf8')
    assert p.returncode == 0, (label, p.stderr)


def pins(path):
    net = sx.loads(path.read_text(encoding='utf8'))
    return {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(t, 'name')[1]
            for t in one(net, 'nets')[1:] for n in t if tag(n) == 'node'}


def main(apply=False):
    OUT.mkdir(parents=True, exist_ok=True)
    boms = [ROOT / 'hardware/rev1/bom.csv', ROOT / 'hardware/docs/prototype-bom.csv']
    if apply:
        assert not (OUT / 'before.net').exists(), 'One-shot already attempted; inspect recovery'
        for p in [SOURCE, *boms]:
            dest = OUT / 'before' / p.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
        command('net-before', [K / 'kicad-cli.exe', 'sch', 'export', 'netlist', '-o', OUT / 'before.net', ROOT / 'hardware/popcalc.kicad_sch'])
        tree = sx.loads(SOURCE.read_text(encoding='utf8'))
        root_id = one(sx.loads((ROOT / 'hardware/popcalc.kicad_sch').read_text(encoding='utf8')), 'uuid')[1]
        sw = next(n for n in tree if tag(n) == 'symbol' and any(tag(p) == 'property' and p[1:3] == ['Reference', 'SW50'] for p in n))
        fields = {p[1]: p for p in sw if tag(p) == 'property'}
        assert fields['Footprint'][2] == ''
        fields['Footprint'][2] = LAND
        fields['Datasheet'][2] = 'https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65'
        for k, v in [('MPN', 'EVP0AFB65'), ('Manufacturer', 'Panasonic')]:
            sw.append(sx.loads(f'(property "{k}" "{v}" (at 78.74 116.84 0) (effects (font (size 1 1))) (hide yes))'))
        labels = [n for n in tree if tag(n) == 'label' and n[1] == 'P4_EN' and one(n, 'at')[1:3] == [68.58, 116.84]]
        assert len(labels) == 1
        labels[0][1] = 'RESET_CONTACT'
        w = Sheet('debug_reset_contact_closure', 'P4 reset contact current limit', 1)
        w.id = one(tree, 'uuid')[1]
        w.component('Device:R', 'R60', '330R 1%', 78.74, 135.89,
                    {'1': 'P4_EN', '2': 'RESET_CONTACT'},
                    footprint='Resistor_SMD:R_0603_1608Metric', mpn=MPN, refpos=(88.9,129.54))
        new = [sx.loads(s) for s in w.objects]
        resistor = next(n for n in new if tag(n) == 'symbol')
        props = {p[1]: p for p in resistor if tag(p) == 'property'}
        props['Datasheet'][2] = URL
        resistor.append(sx.loads('(property "Manufacturer" "Yageo" (at 78.74 147.32 0) (effects (font (size 1 1))) (hide yes))'))
        path = one(one(one(resistor, 'instances'), 'project'), 'path')
        path[1] = '/' + root_id + '/' + w.id
        assert any(tag(n) == 'symbol' and n[1] == 'Device:R' for n in one(tree, 'lib_symbols'))
        tree.extend(new)
        SOURCE.write_text(sx.dumps(tree) + '\n', encoding='utf8')
        for p in boms:
            with p.open(newline='', encoding='utf8') as f: rows = list(csv.DictReader(f))
            assert not any(r['reference'] == 'R60' for r in rows)
            for row in rows:
                if row['reference'] == 'SW50':
                    row.update(footprint=LAND, manufacturer_part_number='EVP0AFB65', datasheet=fields['Datasheet'][2],
                               verification_status='SERVICE RESET WITH330R CONTACT CURRENT LIMIT; pulse/bounce/module timing and physical access pending')
            row = copy.deepcopy(next(r for r in rows if r['reference'] == 'R8'))
            row.update(reference='R60', description='330R 1% P4 reset contact series limiter',
                       manufacturer_part_number=MPN, datasheet=URL,
                       verification_status='MANUFACTURER330R1%0603; conditional3.6V peak11.02mA/39.67mW; waveform/assembly qualification pending')
            rows.append(row)
            with p.open('w', newline='', encoding='utf8') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0]); writer.writeheader(); writer.writerows(rows)
    command('net-after', [K / 'kicad-cli.exe', 'sch', 'export', 'netlist', '-o', OUT / 'after.net', ROOT / 'hardware/popcalc.kicad_sch'])
    a, b = pins(OUT / 'before.net'), pins(OUT / 'after.net')
    assert set(b) - set(a) == {('R60','1'), ('R60','2')}
    assert set(a) <= set(b)
    assert all(a[k] == b[k] for k in a if k != ('SW50','1'))
    assert b['R60','1'] == a['SW50','1'] == b['C8','1'] == b['R8','2']
    assert b['R60','2'] == b['SW50','1'] != b['R60','1']
    assert b['SW50','2'] == b['C8','2'] == 'GND'
    result = dict(reset_connection_before=a['SW50','1'], reset_connection_after=b['SW50','1'],
                  new_resistor_pins={'1':b['R60','1'],'2':b['R60','2']},
                  every_other_existing_pin_preserved=True, startup_RC_preserved=True,
                  conditional_supply_max_V=3.6, resistance_min_ohm=326.7,
                  conditional_initial_contact_current_max_A=3.6/326.7,
                  conditional_initial_resistor_power_W=3.6**2/326.7,
                  bounds_are_not_measured_rail_limits=True, physical_verified=False,
                  limitations=['C8 tolerance and module/reset waveform remain unqualified',
                              'Hold reset low for the Espressif minimum after discharge; contact bounce is not modelled',
                              'No battery charging or production-ready claim'])
    (OUT / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--apply', action='store_true')
    main(p.parse_args().apply)
