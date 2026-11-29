"""Routine exact-part metadata for23 existing static resistors; no PCB editing."""
from pathlib import Path
import argparse
import csv
import io
import json
import re
import sexpdata as sx
from phase27_key_pullups import ROOT, tag, digest, instance, block_end

OUT = Path('D:/popcalc-offload/phase27-resistor-parts')
BEFORE = OUT / 'before'
BASELINE_DIR = Path('D:/popcalc-offload/phase27-key-pullups/electrical-audit')
MANUFACTURER = 'Yageo'
EXPECTED_SHEETS = 5
PARTS_BY_OHMS = {3090: 'RC0603FR-073K09L', 1780: 'RC0603FR-071K78L',
                 10000: 'RC0603FR-0710KL', 5100: 'RC0603FR-075K1L',
                 470000: 'RC0603FR-07470KL', 150000: 'RC0603FR-07150KL',
                 1000000: 'RC0603FR-071ML', 300000: 'RC0603FR-07300KL',
                 100000: 'RC0603FR-07100KL', 68100: 'RC0603FR-0768K1L'}
REF_VALUES = {'R1': 3090, 'R2': 1780, 'R3': 10000, 'R4': 10000, 'R5': 10000,
              'R6': 5100, 'R7': 5100, 'R8': 10000, 'R9': 10000, 'R10': 10000,
              'R30': 470000, 'R31': 150000, 'R32': 10000, 'R33': 1000000,
              'R34': 300000, 'R35': 100000, 'R36': 100000, 'R37': 100000,
              'R38': 68100, 'R39': 100000, 'R40': 100000, 'R41': 100000, 'R42': 100000}
BOMS = ('hardware/rev1/bom.csv', 'hardware/docs/prototype-bom.csv')
STATUS = 'ROUTINE PASSIVE SELECTION:manufacturer1%0603 part verified; value/net/PCB unchanged; circuit/thermal/assembly qualification pending'


def ohms(value):
    match = re.match(r'^(\d+(?:\.\d+)?)([RkM]?)(?:\s|$)', value)
    assert match, value
    return float(match[1]) * {'': 1, 'R': 1, 'k': 1000, 'M': 1000000}[match[2]]


def props(node):
    return {x[1]: x for x in node if tag(x) == 'property'}


def url(ref):
    return 'https://www.yageogroup.com/component-documentation/download/specsheet/' + PARTS_BY_OHMS[REF_VALUES[ref]]


def apply():
    assert not BEFORE.exists(), 'One-shot: inspect recovery and verify; do not overwrite'
    baseline = json.loads((BASELINE_DIR / 'source-after.json').read_text())
    assert all(digest(ROOT / p) == h for p, h in baseline.items()), 'Production changed; inspect before applying'
    specs = {x['MPN']: x for x in json.loads((OUT / 'manufacturer-specs.json').read_text())}
    for value, mpn in PARTS_BY_OHMS.items():
        spec = specs[mpn]
        assert spec['verified'] and spec['resistance_ohm'] == value
        assert digest(Path(spec['source'])) == spec['pdf_sha256']
    replacements = {}
    plan = []
    connection = json.loads((BASELINE_DIR / 'connectivity.json').read_text())
    for path in sorted((ROOT / 'hardware/schematics').glob('*.kicad_sch')):
        raw = path.read_bytes()
        text = raw.decode('utf8')
        tree = sx.loads(text)
        targets = [(props(n)['Reference'][2], n) for n in tree if tag(n) == 'symbol'
                   and props(n).get('Reference', [None, None, None])[2] in REF_VALUES]
        if not targets:
            continue
        for ref, node in targets:
            p = props(node)
            assert ohms(p['Value'][2]) == REF_VALUES[ref]
            assert p['Footprint'][2] == 'Resistor_SMD:R_0603_1608Metric'
            assert 'MPN' not in p and p['Datasheet'][2] == ''
            index = text.index('(property "Reference" "' + ref + '"')
            starts = list(re.finditer(r'\(symbol\s+\(lib_id\s+', text[:index]))
            assert starts
            start = starts[-1].start()
            end = block_end(text, start)
            old = text[start:end]
            at = next(x[1:] for x in node if tag(x) == 'at')
            fields = ''.join(' (property "' + name + '" "' + value + '" (at '
                             + ' '.join(map(str, at)) + ') (effects (font (size 1 1))) (hide yes))'
                             for name, value in [('MPN', PARTS_BY_OHMS[REF_VALUES[ref]]), ('Manufacturer', MANUFACTURER)])
            assert old.count('(pin "1"') == 1
            new = old.replace('(property "Datasheet" ""', '(property "Datasheet" "' + url(ref) + '"', 1)
            new = new.replace('(pin "1"', fields + ' (pin "1"', 1)
            text = text[:start] + new + text[end:]
            plan.append({'reference': ref, 'sheet': str(path.relative_to(ROOT)).replace('\\', '/'),
                         'value_unchanged': p['Value'][2], 'MPN': PARTS_BY_OHMS[REF_VALUES[ref]],
                         'pins': connection[ref]['pins'], 'datasheet': url(ref)})
        replacements[str(path.relative_to(ROOT)).replace('\\', '/')] = text.encode('utf8')
    assert {x['reference'] for x in plan} == set(REF_VALUES) and len(plan) == len(REF_VALUES)
    for name in BOMS:
        raw = (ROOT / name).read_bytes()
        rows = {r['reference']: r for r in csv.DictReader(io.StringIO(raw.decode('utf8')))}
        lines = raw.splitlines(keepends=True)
        for ref, value in REF_VALUES.items():
            row = rows[ref]
            assert ohms(row['description']) == value and not row['manufacturer_part_number']
            row.update(manufacturer_part_number=PARTS_BY_OHMS[value], datasheet=url(ref), verification_status=STATUS)
            stream = io.StringIO(newline='')
            csv.DictWriter(stream, fieldnames=list(row), lineterminator='').writerow(row)
            indexes = [i for i, line in enumerate(lines) if line.startswith((ref + ',').encode())]
            assert len(indexes) == 1
            i = indexes[0]
            ending = b'\r\n' if lines[i].endswith(b'\r\n') else b'\n'
            lines[i] = stream.getvalue().encode('utf8') + ending
        replacements[name] = b''.join(lines)
    BEFORE.mkdir(parents=True)
    for name in replacements:
        dest = BEFORE / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / name).read_bytes())
    (BEFORE / 'protected.json').write_text(json.dumps(baseline, indent=2), encoding='utf8')
    (OUT / 'part-plan.json').write_text(json.dumps(plan, indent=2), encoding='utf8')
    for name, content in replacements.items():
        (ROOT / name).write_bytes(content)
    verify(False)


def verify(require_audit=True):
    baseline = json.loads((BEFORE / 'protected.json').read_text())
    plan = json.loads((OUT / 'part-plan.json').read_text())
    sheets = {x['sheet'] for x in plan}
    changed = {p for p, h in baseline.items() if digest(ROOT / p) != h}
    assert changed == sheets and len(sheets) == EXPECTED_SHEETS
    for name in sheets:
        old = sx.loads((BEFORE / name).read_text(encoding='utf8'))
        new = sx.loads((ROOT / name).read_text(encoding='utf8'))
        for row in (x for x in plan if x['sheet'] == name):
            ref = row['reference']
            a, b = instance(old, ref), instance(new, ref)
            ap, bp = props(a), props(b)
            assert set(bp) - set(ap) == {'MPN', 'Manufacturer'}
            assert bp['MPN'][2] == row['MPN'] and bp['Manufacturer'][2] == MANUFACTURER
            assert bp['Datasheet'][2] == row['datasheet'] and ap['Datasheet'][2] == ''
            assert all(ap[k] == bp[k] for k in set(ap) - {'Datasheet'})
            a[:] = [x for x in a if tag(x) != 'property'] + list(ap.values())
            b[:] = [x for x in b if tag(x) != 'property'] + list(ap.values())
        assert old == new, ('Non-metadata change', name)
    for name in BOMS:
        parse = lambda p: {r['reference']: r for r in csv.DictReader(io.StringIO(p.read_text(encoding='utf8')))}
        a, b = parse(BEFORE / name), parse(ROOT / name)
        assert a.keys() == b.keys()
        assert {r for r in a if a[r] != b[r]} == set(REF_VALUES)
        for ref, value in REF_VALUES.items():
            assert b[ref]['manufacturer_part_number'] == PARTS_BY_OHMS[value]
            assert b[ref]['datasheet'] == url(ref) and b[ref]['verification_status'] == STATUS
            assert {k for k in a[ref] if a[ref][k] != b[ref][k]} == {'manufacturer_part_number', 'datasheet', 'verification_status'}
    result = {'status': f'PASS:{len(REF_VALUES)} routine resistor metadata selections; no circuit change',
              'references': sorted(REF_VALUES), 'schematic_sheets': sorted(sheets),
              'values_pins_UUIDs_coordinates_footprints_preserved': True, 'PCB_byte_identical': True,
              'physical_tested': False, 'audit_completed': False,
              'recovery': str(BEFORE), 'PCB_sha256': baseline['hardware/popcalc.kicad_pcb']}
    if require_audit:
        audit = json.loads((OUT / 'electrical-audit/audit.json').read_text())
        assert audit['electrical_nodes_identical_to_reference'] and audit['pin_memberships'] == 537
        assert audit['pcb_sha256_after'] == result['PCB_sha256']
        assert audit['charging']['hardware_disabled_as_drawn']
        assert audit['default_ERC']['severity']['error'] == audit['expanded_ERC']['severity']['error'] == 0
        result.update(audit_completed=True, pin_memberships=537,
                      default_ERC=audit['default_ERC'], expanded_ERC=audit['expanded_ERC'])
    (OUT / 'metadata-delta.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    apply() if args.apply else verify()
