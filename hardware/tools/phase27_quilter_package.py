"""Verify the flat upload-only KiCad package, without editing production files.

Quilter needs all ten sheets. Directory flattening is permitted ONLY in root
Sheetfile properties; no symbols, annotations, electrical data or PCB edits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
BASE = Path('D:/popcalc-offload/phase27-quilter-sync-flash-series')
KICAD = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tag(value):
    return str(value[0]) if isinstance(value, list) and value else ''


def one(value, name):
    found = [v for v in value if tag(v) == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def electrical(path):
    tree = sx.loads(path.read_text(encoding='utf-8'))
    components = {}
    for component in one(tree, 'components')[1:]:
        ref = one(component, 'ref')[1]
        assert ref not in components, ('Duplicate reference', ref)
        for prop in component:
            if tag(prop) == 'property' and one(prop, 'name')[1] == 'Sheetfile':
                value = one(prop, 'value')
                relative = Path(value[1])
                assert relative.parent.as_posix() in ('.', 'schematics')
                value[1] = relative.name
        # Retain all component metadata, including UUIDs, fields and sheet paths.
        components[ref] = component
    nets = {}
    for net in one(tree, 'nets')[1:]:
        name = one(net, 'name')[1]
        assert name not in nets, ('Duplicate net', name)
        # Numeric net codes may change on export; electrical identities may not.
        nets[name] = sorted(
            (tuple(tuple(x) for x in node[1:]) for node in net if tag(node) == 'node'),
            key=repr,
        )
    return components, nets


def verify_package(package, checkpoint=None):
    plan = json.loads((BASE / 'input-plan.json').read_text())
    protected = json.loads(checkpoint.read_text()) if checkpoint else plan['protected_sources']
    assert all(sha(ROOT / p) == h for p, h in protected.items()), 'Source checkpoint changed'
    expected = {'popcalc.kicad_pcb', 'popcalc.kicad_pro', 'popcalc.kicad_sch'}
    original = sx.loads((ROOT / 'hardware/popcalc.kicad_sch').read_text())
    count = 0
    for sheet in original:
        if tag(sheet) != 'sheet':
            continue
        prop = next(p for p in sheet if tag(p) == 'property' and p[1] == 'Sheetfile')
        relative = Path(prop[2])
        assert relative.parent.as_posix() == 'schematics'
        source = ROOT / 'hardware' / relative
        target = package / relative.name
        assert target.read_bytes() == source.read_bytes(), ('Child changed', relative)
        prop[2] = relative.name
        expected.add(relative.name)
        count += 1
    assert count == 9
    assert original == sx.loads((package / 'popcalc.kicad_sch').read_text()), 'Unexpected root edit'
    # KiCad's exporter may create local UI-state .kicad_prl files. Never upload
    # those; reject any other unexpected file rather than silently including it.
    assert {p.name for p in package.iterdir() if p.suffix != '.kicad_prl'} == expected, 'Missing or extra upload files'
    assert (package / 'popcalc.kicad_pro').read_bytes() == (ROOT / 'hardware/popcalc.kicad_pro').read_bytes()
    assert sha(package / 'popcalc.kicad_pcb') == json.loads((BASE / 'creation.json').read_text())['output_sha256']
    return protected, expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--power-annotations', action='store_true',
                        help='Verify the corrected upload against the newer production checkpoint')
    args = parser.parse_args()
    report_dir = Path('D:/popcalc-offload/phase27-power-annotations') if args.power_annotations else BASE
    target = args.package or BASE / ('upload-annotated' if args.power_annotations else 'upload-flat')
    checkpoint = report_dir / 'source-after.json' if args.power_annotations else None
    protected, expected = verify_package(target, checkpoint)
    output = report_dir / 'package-verification.net'
    command = [str(KICAD), 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(output), str(target / 'popcalc.kicad_sch')]
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    (report_dir / 'package-verification.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    assert result.returncode == 0, result.stdout + result.stderr
    actual = electrical(output)
    baseline = electrical(Path('D:/popcalc-offload/phase27-flash-series/electrical-audit/production.net'))
    assert actual == baseline, 'Component metadata or electrical connectivity changed'
    assert all(sha(ROOT / p) == h for p, h in protected.items()), 'Production files changed'
    report = {
        'files': {name: sha(target / name) for name in sorted(expected)},
        'components': len(actual[0]), 'nets': len(actual[1]),
        'memberships': sum(len(v) for v in actual[1].values()),
        'full_component_metadata_and_net_memberships_equal': True,
        'root_change': 'Nine Sheetfile directory prefixes removed; nothing else',
        'production_unchanged': True, 'export_command': command,
        'export_messages': result.stdout + result.stderr,
        'quilter_matching_verified_by_this_local_tool': False,
        'browser_result_recorded_separately': True,
    }
    (report_dir / 'package-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
