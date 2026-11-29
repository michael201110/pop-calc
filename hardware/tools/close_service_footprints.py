"""Close four routine package gaps without changing any electrical connection.

The remaining reset/connector/OFF-switch choices need separate circuit review.
One-shot --apply preserves originals on D:. Default mode verifies the result.
"""
from pathlib import Path
import argparse
import copy
import csv
import hashlib
import io
import json
import shutil
import subprocess
import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/schematic-footprint-closure-20261026')
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
PANASONIC = 'https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evp0afb65'
LED = 'https://www.kingbrightusa.com/images/catalog/spec/apt1608sgc.pdf'
PARTS = {
    'D50': dict(sheet='exam', value='APT1608SGC', footprint='popcalc:LED_Kingbright_APT1608SGC',
                MPN='APT1608SGC', Manufacturer='Kingbright', Datasheet=LED,
                status='MANUFACTURER LAND/POLARITY REVIEWED; green request indicator only; visibility/assembly qualification pending'),
    'JP1': dict(sheet='power', value='CHARGE ENABLE - OPEN / DO NOT BRIDGE',
                footprint='Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm', MPN='PCB_FEATURE_OPEN_SOLDER_JUMPER',
                Manufacturer='PCB copper feature; no purchased component', Datasheet='',
                status='0.30mm OPEN copper gap; no paste; MUST REMAIN UNBRIDGED; charging not qualified'),
    'SW51': dict(sheet='debug', value='P4_BOOT', footprint='popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm',
                MPN='EVP0AFB65', Manufacturer='Panasonic', Datasheet=PANASONIC,
                status='EXISTING KEYPAD PART REUSED FOR SERVICE BOOT INPUT; 0.65mm nominal; access/bounce/assembly validation pending'),
    'SW52': dict(sheet='debug', value='C6_BOOT', footprint='popcalc:SW_Panasonic_EVP0AFB65_3x2.6mm',
                MPN='EVP0AFB65', Manufacturer='Panasonic', Datasheet=PANASONIC,
                status='EXISTING KEYPAD PART REUSED FOR SERVICE BOOT INPUT; no external C6 pull-up is inferred; access/assembly validation pending'),
}
tag = lambda n: str(n[0]) if isinstance(n, list) and n else ''
one = lambda n, k: next(v for v in n if tag(v) == k)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def run(label, args):
    p = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
    (OUT / (label + '.log')).write_text(p.stdout + p.stderr, encoding='utf8')
    assert p.returncode == 0, (label, p.stderr)


def modify(tree, wanted):
    changed = copy.deepcopy(tree)
    seen = set()
    for n in changed:
        if tag(n) != 'symbol':
            continue
        props = {v[1]: v for v in n if tag(v) == 'property'}
        ref = props['Reference'][2]
        if ref not in wanted:
            continue
        p = PARTS[ref]
        assert props['Footprint'][2] == '', (ref, 'Expected unassigned footprint')
        at = one(n, 'at')[1:]
        for key, value in [('Value', p['value']), ('Footprint', p['footprint']),
                           ('MPN', p['MPN']), ('Manufacturer', p['Manufacturer']), ('Datasheet', p['Datasheet'])]:
            if key in props:
                props[key][2] = value
            else:
                field = sx.loads(f'(property {json.dumps(key)} {json.dumps(value)} (at {at[0]} {at[1]} 0) (effects (font (size 1 1))) (hide yes))')
                n.append(field)
        seen.add(ref)
    assert seen == wanted
    return changed


def main(apply=False):
    OUT.mkdir(parents=True, exist_ok=True)
    files = [ROOT / 'hardware/schematics' / (s + '.kicad_sch') for s in sorted({p['sheet'] for p in PARTS.values()})]
    boms = [ROOT / 'hardware/rev1/bom.csv', ROOT / 'hardware/docs/prototype-bom.csv']
    if apply:
        assert not (OUT / 'receipt.json').exists(), 'Already applied; verify instead'
        for f in files + boms:
            dest = OUT / 'before' / f.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists(), 'Do not overwrite recovery'
            shutil.copy2(f, dest)
        run('net-before', [K / 'kicad-cli.exe', 'sch', 'export', 'netlist', '-o', OUT / 'before.net', ROOT / 'hardware/popcalc.kicad_sch'])
        for f in files:
            tree = sx.loads(f.read_text(encoding='utf8'))
            wanted = {r for r, p in PARTS.items() if f.stem == p['sheet']}
            f.write_text(sx.dumps(modify(tree, wanted)) + '\n', encoding='utf8')
        for f in boms:
            with f.open(newline='', encoding='utf8') as stream:
                rows = list(csv.DictReader(stream))
            assert len(rows) == len({r['reference'] for r in rows})
            for row in rows:
                ref = row['reference']
                if ref in PARTS:
                    p = PARTS[ref]
                    row.update(description=p['value'], footprint=p['footprint'],
                               manufacturer_part_number=p['MPN'], datasheet=p['Datasheet'], verification_status=p['status'])
            with f.open('w', newline='', encoding='utf8') as stream:
                w = csv.DictWriter(stream, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
        (OUT / 'receipt.json').write_text(json.dumps({str(f.relative_to(ROOT)): sha(f) for f in files + boms}, indent=2))
    receipt = json.loads((OUT / 'receipt.json').read_text(encoding='utf8'))
    assert all(sha(ROOT / f) == h for f, h in receipt.items())
    for f in files:
        before = sx.loads((OUT / 'before' / f.relative_to(ROOT)).read_text(encoding='utf8'))
        actual = sx.loads(f.read_text(encoding='utf8'))
        assert actual == modify(before, {r for r, p in PARTS.items() if p['sheet'] == f.stem})
    for f in boms:
        with (OUT / 'before' / f.relative_to(ROOT)).open(newline='', encoding='utf8') as stream:
            before = {r['reference']: r for r in csv.DictReader(stream)}
        with f.open(newline='', encoding='utf8') as stream:
            after = {r['reference']: r for r in csv.DictReader(stream)}
        assert before.keys() == after.keys()
        assert all(before[r] == after[r] for r in before if r not in PARTS)
    run('net-after', [K / 'kicad-cli.exe', 'sch', 'export', 'netlist', '-o', OUT / 'after.net', ROOT / 'hardware/popcalc.kicad_sch'])
    old = sx.loads((OUT / 'before.net').read_text(encoding='utf8')); new = sx.loads((OUT / 'after.net').read_text(encoding='utf8'))
    assert one(old, 'nets') == one(new, 'nets'), 'Electrical membership changed'
    components = {one(c, 'ref')[1]: c for c in one(new, 'components')[1:]}
    missing = [r for r, c in components.items() if not any(tag(v) == 'footprint' and v[1] for v in c)]
    report = dict(assigned=PARTS, components=len(components), remaining_unassigned=missing,
                  all_electrical_connections_preserved=True, charging_jumper_still_open=True,
                  physical_verified=False, status='SCHEMATIC PACKAGE PROGRESS; NOT FULL ELECTRICAL CLOSURE')
    (OUT / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'assigned'}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--apply', action='store_true')
    main(p.parse_args().apply)
