"""Verify the approved J1 metadata delta against exact SD recovery copies."""
from pathlib import Path
import csv
import hashlib
import io
import json
import sexpdata as sx

R = Path(__file__).resolve().parents[2]
B = Path(r'D:\popcalc-offload\phase27-j1-approved\before')
V = R / 'hardware/validation/phase27-j1-approved'
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
one = lambda tree, name: next(x for x in tree if tag(x) == name)


def main():
    before = json.loads((B / 'protected-before.json').read_text())
    changed = [name for name, digest in before.items()
               if hashlib.sha256((R / name).read_bytes()).hexdigest() != digest]
    assert changed == ['hardware/schematics/usb.kicad_sch'], changed
    relative = 'hardware/schematics/usb.kicad_sch'
    old = sx.loads((B / relative).read_text(encoding='utf8'))
    new = sx.loads((R / relative).read_text(encoding='utf8'))
    def instance(tree):
        return next(x for x in tree if tag(x) == 'symbol' and
                    any(tag(p) == 'property' and p[1:3] == ['Reference', 'J1'] for p in x))
    old_j1, new_j1 = instance(old), instance(new)
    props = lambda x: {p[1]: p[2] for p in x if tag(p) == 'property'}
    op, np = props(old_j1), props(new_j1)
    delta = {k: [op.get(k), np.get(k)] for k in set(op) | set(np) if op.get(k) != np.get(k)}
    assert set(delta) == {'Value', 'Footprint', 'Datasheet', 'MPN', 'Manufacturer'}
    assert np['MPN'] == np['Value'] == 'USB4105-GF-A' and np['Manufacturer'] == 'GCT'
    # Whole document must become structurally identical after restoring these properties.
    new_j1[:] = [p for p in new_j1 if tag(p) != 'property'] + [p for p in old_j1 if tag(p) == 'property']
    old_j1[:] = [p for p in old_j1 if tag(p) != 'property'] + [p for p in old_j1 if tag(p) == 'property']
    assert old == new, 'Unexpected schematic change outside approved J1 properties'
    for name in ['hardware/rev1/bom.csv', 'hardware/docs/prototype-bom.csv']:
        parse = lambda p: {r['reference']: r for r in csv.DictReader(io.StringIO(p.read_text(encoding='utf8')))}
        a, b = parse(B / name), parse(R / name)
        assert a.keys() == b.keys()
        assert [ref for ref in a if a[ref] != b[ref]] == ['J1']
        assert b['J1']['manufacturer_part_number'] == 'USB4105-GF-A'
    def nodes(path):
        tree = sx.loads(path.read_text(encoding='utf8'))
        return {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1]
                for net in one(tree, 'nets')[1:] for n in net if tag(n) == 'node'}
    prior, current = nodes(B / 'electrical-audit/production.net'), nodes(V / 'production.net')
    assert prior == current
    assert len([key for key in current if key[0] == 'J1']) == 17
    audit = json.loads((V / 'audit.json').read_text())
    assert audit['charging']['hardware_disabled_as_drawn']
    assert audit['native']['tracks'] == audit['native']['vias'] == audit['native']['zones'] == 0
    result = dict(status='PASS: owner-approved J1 connector metadata only', approval='Approve J1 connector only',
                  changed_protected_files=changed, changed_properties=delta, J1_terminal_nets_preserved=17,
                  all_pin_memberships_preserved=len(current), all_other_schematic_content_preserved=True,
                  other_BOM_rows_preserved=True, PCB_byte_identical=True, physical_tests=False,
                  PCB_sha256=before['hardware/popcalc.kicad_pcb'], recovery=str(B))
    (V / 'j1-delta.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
