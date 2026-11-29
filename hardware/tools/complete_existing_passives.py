"""Select exact existing passives without changing circuits, lands or the PCB.

One-shot --apply saves a D: recovery snapshot before any edit. Default is a
read-only verification of that operation. Nameplate selection is not biased
capacitance, assembled thermal, transient, SI or mechanical qualification.
"""
import argparse
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess

from phase27_sch_common import ROOT, H, load, save, kids, one, settings, erc_summary
from phase27_complete_endpoints import netlist_semantics

OUT = Path('D:/popcalc-offload/existing-passive-completion-20261026')
BOMS = [H/'rev1/bom.csv', H/'docs/prototype-bom.csv']
SELECTIONS = {}


def select(refs, mpn, nominal, voltage, height, footprint, kind='capacitor'):
    for ref in refs.split():
        SELECTIONS[ref] = dict(mpn=mpn, nominal=nominal, voltage_V=voltage,
                               height_max_mm=height, footprint=footprint,
                               kind=kind, manufacturer='Yageo',
                               datasheet='https://www.yageogroup.com/download/specsheet/'+mpn)


select('C2 C6 C7 C401', 'CC0603KRX7R7BB104', '100nF', 16, .9,
       'Capacitor_SMD:C_0603_1608Metric')
select('C8 C18 C19 C20 C21 C402', 'CC0603KRX7R7BB105', '1uF', 16, .9,
       'Capacitor_SMD:C_0603_1608Metric')
select('C1 C4 C5', 'CC0805KKX5R6BB106', '10uF', 10, .95,
       'Capacitor_SMD:C_0805_2012Metric')
select('C3', 'CC0805KKX7R6BB475', '4.7uF', 10, 1.45,
       'Capacitor_SMD:C_0805_2012Metric')
select('R11', 'RC0603FR-071KL', '1k', None, .55,
       'Resistor_SMD:R_0603_1608Metric', 'resistor')
SELECTIONS['R11']['datasheet'] = 'https://www.yageogroup.com/component-documentation/download/specsheet/RC0603FR-071KL'
STATUS = ('EXACT ROUTINE PASSIVE SELECTED; original value/net/footprint retained; '
          'effective capacitance, system/thermal/assembly qualification pending; not a purchasing release')
FIELDS = {'MPN', 'Manufacturer', 'Datasheet', 'Height_max_mm'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(name, args):
    result = subprocess.run([str(a) for a in args], cwd=ROOT, capture_output=True,
                            text=True, encoding='utf8', errors='replace')
    (OUT/(name+'.log')).write_text(result.stdout+result.stderr, encoding='utf8')
    assert result.returncode == 0, (name, result.stdout, result.stderr)


def reference(symbol):
    return next(str(p[2]) for p in kids(symbol, 'property') if p[1] == 'Reference')


def strip_selected_metadata(tree):
    tree = copy.deepcopy(tree)
    for symbol in kids(tree, 'symbol'):
        if reference(symbol) in SELECTIONS:
            symbol[:] = [x for x in symbol if not (isinstance(x, list) and x
                         and str(x[0]) == 'property' and str(x[1]) in FIELDS)]
    return tree


def update_bom(path):
    # Preserve every unrelated row byte-for-byte, including historical notes.
    lines = path.read_bytes().splitlines(keepends=True)
    header = next(csv.reader([lines[0].decode('utf-8-sig')]))
    out = [lines[0]]
    seen = set()
    for line in lines[1:]:
        values = next(csv.reader([line.decode('utf8')]))
        row = dict(zip(header, values))
        ref = row['reference']
        if ref not in SELECTIONS:
            out.append(line)
            continue
        part = SELECTIONS[ref]
        assert not row['manufacturer_part_number'], ('MPN already selected', ref)
        assert row['footprint'] == part['footprint']
        row.update(manufacturer_part_number=part['mpn'], datasheet=part['datasheet'],
                   verification_status=STATUS)
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=header, lineterminator='\r\n' if line.endswith(b'\r\n') else '\n')
        writer.writerow(row)
        out.append(stream.getvalue().encode('utf8'))
        seen.add(ref)
    assert seen == set(SELECTIONS), seen
    path.write_bytes(b''.join(out))


def apply():
    assert not OUT.exists(), 'Recovery/output already exists: verify; do not overwrite it'
    OUT.mkdir(parents=True)
    schematics = [H/'popcalc.kicad_sch', *sorted((H/'schematics').glob('*.kicad_sch'))]
    protected = [*schematics, *BOMS, H/'popcalc.kicad_pcb', H/'popcalc.kicad_pro',
                 H/'libraries/symbols/popcalc.kicad_sym']
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in protected}
    (OUT/'source-before.json').write_text(json.dumps(hashes, indent=2)+'\n', encoding='utf8')
    for p in protected:
        destination = OUT/'before'/p.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, destination)
    cli = settings()/'kicad-cli.exe'
    run('before-netlist', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
                          '-o', OUT/'before.net', H/'popcalc.kicad_sch'])
    changed = []
    seen = set()
    try:
        for path in schematics:
            tree = load(path)
            original = copy.deepcopy(tree)
            for symbol in kids(tree, 'symbol'):
                ref = reference(symbol)
                if ref not in SELECTIONS:
                    continue
                part = SELECTIONS[ref]
                props = {str(p[1]): p for p in kids(symbol, 'property')}
                assert str(props['Value'][2]).startswith(part['nominal']), (ref, props['Value'][2])
                assert props['Footprint'][2] == part['footprint']
                assert not props.get('MPN', ['', '', ''])[2], ('MPN already selected', ref)
                for field, value in {'MPN': part['mpn'], 'Manufacturer': part['manufacturer'],
                                     'Datasheet': part['datasheet'],
                                     'Height_max_mm': str(part['height_max_mm'])}.items():
                    if field not in props:
                        prop = copy.deepcopy(props['Footprint'])
                        prop[1] = field
                        symbol.append(prop)
                    else:
                        prop = props[field]
                    prop[2] = value
                seen.add(ref)
            assert strip_selected_metadata(original) == strip_selected_metadata(tree)
            if tree != original:
                save(path, tree)
                changed.append(str(path.relative_to(ROOT)))
        assert seen == set(SELECTIONS), seen
        for path in BOMS:
            update_bom(path)
            changed.append(str(path.relative_to(ROOT)))
        run('after-netlist', [cli, 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
                             '-o', OUT/'after.net', H/'popcalc.kicad_sch'])
        assert netlist_semantics(OUT/'before.net') == netlist_semantics(OUT/'after.net'), 'electrical change'
        for p in protected:
            if str(p.relative_to(ROOT)) not in changed:
                assert digest(p) == hashes[str(p.relative_to(ROOT))], ('protected file changed', p)
        run('erc', [cli, 'sch', 'erc', '--format', 'json', '-o', OUT/'erc.json', H/'popcalc.kicad_sch'])
        assert erc_summary(OUT/'erc.json')[0]['error'] == 0
    except Exception:
        for p in protected:
            if digest(p) != hashes[str(p.relative_to(ROOT))]:
                shutil.copy2(OUT/'before'/p.relative_to(ROOT), p)
        raise
    result = dict(selections=SELECTIONS, changed_files=changed,
                  components=len(netlist_semantics(OUT/'after.net')[0]),
                  electrical_connectivity_values_and_footprints_unchanged=True,
                  erc=erc_summary(OUT/'erc.json'), pcb_unchanged_sha256=digest(H/'popcalc.kicad_pcb'),
                  source_after={str(p.relative_to(ROOT)): digest(p) for p in protected},
                  charging_enabled=False, physical_qualification=False)
    (OUT/'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps({k: v for k, v in result.items() if k not in ('selections', 'source_after')}, indent=2))


def verify():
    result = json.loads((OUT/'result.json').read_text(encoding='utf8'))
    for path, sha in result['source_after'].items():
        assert digest(ROOT/path) == sha, ('source changed since selection', path)
    assert netlist_semantics(OUT/'before.net') == netlist_semantics(OUT/'after.net')
    for path in BOMS:
        rows = {r['reference']: r for r in csv.DictReader(path.open(encoding='utf8', newline=''))}
        for ref, part in SELECTIONS.items():
            assert rows[ref]['manufacturer_part_number'] == part['mpn']
    print('Verified 15 existing passive selections; unchanged circuit, footprints and PCB.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    apply() if args.apply else verify()
