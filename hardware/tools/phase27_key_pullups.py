"""Apply/verify routine exact-part metadata for existing R20-R26, never PCB data.

The Phase27 brief authorizes routine passives with established requirements.
This is not owner approval of a new architecture or a change of pull-up value.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/phase27-key-pullups')
BEFORE = OUT / 'before'
REFS = tuple('R' + str(i) for i in range(20, 27))
MPN = 'RC0603FR-0747KL'
URL = 'https://www.yageogroup.com/component-documentation/download/specsheet/' + MPN
VERIFICATION_STATUS = 'ROUTINE PASSIVE SELECTION:47k1%0603; manufacturer spec verified; value/net/PCB unchanged; no physical qualification'
REL = 'hardware/schematics/keypad.kicad_sch'
FILES = (REL, 'hardware/rev1/bom.csv', 'hardware/docs/prototype-bom.csv')
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def instance(tree, ref):
    return next(n for n in tree if tag(n) == 'symbol'
                and any(tag(p) == 'property' and p[1:3] == ['Reference', ref] for p in n))


def block_end(text, start):
    depth = 0
    quoted = escaped = False
    for i in range(start, len(text)):
        char = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError('Unclosed instance')


def apply():
    assert not BEFORE.exists(), 'One-shot edit: preserve recovery and verify instead of reapplying'
    baseline = json.loads((ROOT / 'hardware/validation/phase27-j1-approved/source-after.json').read_text())
    assert all(digest(ROOT / p) == h for p, h in baseline.items()), 'Inspect changed production first'
    original = {p: (ROOT / p).read_bytes() for p in FILES}
    text = original[REL].decode('utf8')
    for ref in REFS:
        index = text.index('(property "Reference" "' + ref + '"')
        start = text.rfind('(symbol (lib_id ', 0, index)
        assert start >= 0
        end = block_end(text, start)
        old = text[start:end]
        tree = sx.loads(old)
        props = {p[1]: p[2] for p in tree if tag(p) == 'property'}
        assert props['Reference'] == ref and props['Value'] == '47k'
        assert props['Footprint'] == 'Resistor_SMD:R_0603_1608Metric'
        assert props['Datasheet'] == '' and 'MPN' not in props
        at = next(p[1:] for p in tree if tag(p) == 'at')
        new = old.replace('(property "Datasheet" ""', '(property "Datasheet" "' + URL + '"', 1)
        fields = ''.join(' (property "' + name + '" "' + value + '" (at '
                         + ' '.join(map(str, at)) + ') (effects (font (size 1 1))) (hide yes))'
                         for name, value in [('MPN', MPN), ('Manufacturer', 'Yageo')])
        assert new.count(' (pin "1"') == 1
        new = new.replace(' (pin "1"', fields + ' (pin "1"', 1)
        assert [x for x in tree if tag(x) != 'property'] == [x for x in sx.loads(new) if tag(x) != 'property']
        text = text[:start] + new + text[end:]
    replacement = {REL: text.encode('utf8')}
    for name in FILES[1:]:
        rows = {r['reference']: r for r in csv.DictReader(io.StringIO(original[name].decode('utf8')))}
        lines = original[name].splitlines(keepends=True)
        for ref in REFS:
            row = rows[ref]
            assert row['description'] == '47k' and not row['manufacturer_part_number']
            row.update(manufacturer_part_number=MPN, datasheet=URL,
                       verification_status=VERIFICATION_STATUS)
            s = io.StringIO(newline='')
            csv.DictWriter(s, fieldnames=list(row), lineterminator='').writerow(row)
            indexes = [i for i, line in enumerate(lines) if line.startswith((ref + ',').encode())]
            assert len(indexes) == 1
            i = indexes[0]
            newline = b'\r\n' if lines[i].endswith(b'\r\n') else b'\n'
            lines[i] = s.getvalue().encode('utf8') + newline
        replacement[name] = b''.join(lines)
    BEFORE.mkdir(parents=True)
    for name, content in original.items():
        dest = BEFORE / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    (BEFORE / 'protected.json').write_text(json.dumps(baseline, indent=2), encoding='utf8')
    for name, content in replacement.items():
        (ROOT / name).write_bytes(content)
    verify(False)


def verify(require_audit=True):
    baseline = json.loads((BEFORE / 'protected.json').read_text())
    changed = [p for p, h in baseline.items() if digest(ROOT / p) != h]
    assert changed == [REL], changed
    old = sx.loads((BEFORE / REL).read_text(encoding='utf8'))
    new = sx.loads((ROOT / REL).read_text(encoding='utf8'))
    for ref in REFS:
        a, b = instance(old, ref), instance(new, ref)
        ap = {p[1]: p for p in a if tag(p) == 'property'}
        bp = {p[1]: p for p in b if tag(p) == 'property'}
        assert set(bp) - set(ap) == {'MPN', 'Manufacturer'}
        assert bp['MPN'][2] == MPN and bp['Manufacturer'][2] == 'Yageo'
        assert bp['Datasheet'][2] == URL and ap['Datasheet'][2] == ''
        for key in set(ap) - {'Datasheet'}:
            assert ap[key] == bp[key], (ref, key)
        # Restore complete original property structures to prove that the whole
        # sheet, pins, values, positions, orientations and UUIDs are unchanged.
        a[:] = [p for p in a if tag(p) != 'property'] + list(ap.values())
        b[:] = [p for p in b if tag(p) != 'property'] + list(ap.values())
    assert old == new
    for name in FILES[1:]:
        parse = lambda p: {r['reference']: r for r in csv.DictReader(io.StringIO(p.read_text(encoding='utf8')))}
        a, b = parse(BEFORE / name), parse(ROOT / name)
        assert a.keys() == b.keys()
        assert set(r for r in a if a[r] != b[r]) == set(REFS)
        for ref in REFS:
            assert b[ref]['manufacturer_part_number'] == MPN
            assert b[ref]['datasheet'] == URL and b[ref]['verification_status'] == VERIFICATION_STATUS
            assert set(k for k in a[ref] if a[ref][k] != b[ref][k]) == {
                'manufacturer_part_number', 'datasheet', 'verification_status'}
    result = {'status': 'PASS: seven routine passive metadata selections only', 'references': REFS,
              'MPN': MPN, 'source': URL, 'values_connections_positions_unchanged': True,
              'PCB_byte_identical': True, 'physical_tested': False,
              'PCB_sha256': baseline['hardware/popcalc.kicad_pcb'],
              'audit_completed': False, 'recovery': str(BEFORE)}
    if require_audit:
        audit = json.loads((OUT / 'electrical-audit/audit.json').read_text())
        assert audit['electrical_nodes_identical_to_reference'] and audit['pin_memberships'] == 537
        assert audit['charging']['hardware_disabled_as_drawn']
        assert audit['pcb_sha256_after'] == result['PCB_sha256']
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
