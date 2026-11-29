"""One-shot isolated correction of repeated nonphysical power references.

Never edits production or an existing review. Retains all physical components,
symbol UUIDs, pins, positions, nets, PCB bytes and project rules.
"""
import argparse
import copy
import json
import shutil
import subprocess

import sexpdata as sx
import phase27_quilter_package as package

BASE = package.BASE
TARGET = BASE / 'upload-annotated'


def correct(tree):
    result = copy.deepcopy(tree)
    changes = []
    for symbol in result:
        if package.tag(symbol) != 'symbol':
            continue
        ref = next(p for p in symbol if package.tag(p) == 'property' and p[1] == 'Reference')
        if ref[2] != '#PWR01':
            continue
        assert ref[2] == '#PWR01', 'Unexpected parent annotation; inspect instead'
        old = ref[2]
        new = '#PWR04' + str(len(changes) + 1).zfill(2)
        ref[2] = new
        instance = package.one(package.one(symbol, 'instances'), 'project')
        path = package.one(instance, 'path')
        instance_ref = package.one(path, 'reference')
        assert instance_ref[1] == old
        instance_ref[1] = new
        changes.append({'uuid': package.one(symbol, 'uuid')[1], 'before': old, 'after': new})
    assert len(changes) == 9
    return result, changes


def main(create=False):
    source = BASE / 'upload-flat'
    protected, names = package.verify_package(source)
    original = sx.loads((source / 'storage.kicad_sch').read_text())
    expected, changes = correct(original)
    if create:
        assert not TARGET.exists(), 'Preserve existing package; verify instead'
        TARGET.mkdir()
        for name in names:
            shutil.copy2(source / name, TARGET / name)
        (TARGET / 'storage.kicad_sch').write_text(sx.dumps(expected) + '\n', encoding='utf-8')
    assert sx.loads((TARGET / 'storage.kicad_sch').read_text()) == expected
    for name in names - {'storage.kicad_sch'}:
        assert (TARGET / name).read_bytes() == (source / name).read_bytes(), name
    # Undo the nine permitted reference changes and prove whole-tree equality.
    restored = copy.deepcopy(expected)
    by_uuid = {c['uuid']: c for c in changes}
    for symbol in restored:
        if package.tag(symbol) != 'symbol':
            continue
        uid = package.one(symbol, 'uuid')[1]
        if uid not in by_uuid:
            continue
        next(p for p in symbol if package.tag(p) == 'property' and p[1] == 'Reference')[2] = by_uuid[uid]['before']
        package.one(package.one(package.one(package.one(symbol, 'instances'), 'project'), 'path'), 'reference')[1] = by_uuid[uid]['before']
    assert restored == original
    power_refs = []
    for name in names:
        if not name.endswith('.kicad_sch'):
            continue
        for symbol in sx.loads((TARGET / name).read_text()):
            if package.tag(symbol) != 'symbol':
                continue
            ref = next(p[2] for p in symbol if package.tag(p) == 'property' and p[1] == 'Reference')
            if ref.startswith('#PWR'):
                power_refs.append(ref)
    assert len(power_refs) == len(set(power_refs)), 'Repeated power references remain'
    netlist = BASE / 'annotation-verification.net'
    command = [str(package.KICAD), 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(netlist), str(TARGET / 'popcalc.kicad_sch')]
    run = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    (BASE / 'annotation-verification.log').write_text(run.stdout + run.stderr, encoding='utf-8')
    assert run.returncode == 0, run.stdout + run.stderr
    baseline = package.electrical(BASE / 'package-verification.net')
    assert package.electrical(netlist) == baseline, 'Physical component metadata or connectivity changed'
    assert 'annotation errors' not in (run.stdout + run.stderr).lower(), 'Annotation warning remains'
    assert all(package.sha(package.ROOT / p) == h for p, h in protected.items())
    report = {'changes': changes, 'physical_components': len(baseline[0]),
              'nets': len(baseline[1]), 'memberships': sum(map(len, baseline[1].values())),
              'component_metadata_and_connectivity_unchanged': True,
              'production_unchanged': True, 'annotation_export_warning_cleared': True,
              'export_command': command, 'messages': run.stdout + run.stderr,
              'files': {name: package.sha(TARGET / name) for name in sorted(names)},
              'quilter_matching_verified': False}
    (BASE / 'annotation-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create', action='store_true')
    main(parser.parse_args().create)
