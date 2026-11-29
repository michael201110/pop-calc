"""Apply/verify the proven nonphysical power-reference correction in production.

One-shot --apply. No board, physical component, BOM or library modifications.
"""
import argparse
import json
from pathlib import Path
import subprocess

import sexpdata as sx
import phase27_quilter_annotation as correction
import phase27_quilter_package as package

OUT = Path('D:/popcalc-offload/phase27-power-annotations')
SOURCE = package.ROOT / 'hardware/schematics/storage.kicad_sch'
KEY = 'hardware/schematics/storage.kicad_sch'


def main(apply=False):
    parent = json.loads((package.BASE / 'input-plan.json').read_text())['protected_sources']
    if apply:
        assert not (OUT / 'before').exists(), 'One-shot correction already attempted; verify instead'
        assert all(package.sha(package.ROOT / p) == h for p, h in parent.items())
        old = SOURCE.read_bytes()
        original = sx.loads(old.decode('utf-8'))
        fixed, changes = correction.correct(original)
        reviewed = sx.loads((package.BASE / 'upload-annotated/storage.kicad_sch').read_text())
        assert fixed == reviewed, 'Differs from the actual successful Quilter review'
        backup = OUT / 'before' / KEY
        backup.parent.mkdir(parents=True)
        backup.write_bytes(old)
        (OUT / 'source-before.json').write_text(json.dumps(parent, indent=2))
        SOURCE.write_text(sx.dumps(fixed) + '\n', encoding='utf-8')
        (OUT / 'correction.json').write_text(json.dumps({'changes': changes,
            'after_sha256': package.sha(SOURCE), 'changed_source': KEY}, indent=2))
    receipt = json.loads((OUT / 'correction.json').read_text())
    assert package.sha(SOURCE) == receipt['after_sha256']
    original = sx.loads((OUT / 'before' / KEY).read_text())
    fixed, changes = correction.correct(original)
    assert sx.loads(SOURCE.read_text()) == fixed
    assert changes == receipt['changes']
    assert all(package.sha(package.ROOT / p) == h for p, h in parent.items() if p != KEY)
    command = [str(package.KICAD), 'sch', 'export', 'netlist', '--format', 'kicadsexpr',
               '-o', str(OUT / 'production.net'), str(package.ROOT / 'hardware/popcalc.kicad_sch')]
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8')
    (OUT / 'export.log').write_text(result.stdout + result.stderr, encoding='utf-8')
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'annotation errors' not in (result.stdout + result.stderr).lower()
    baseline = package.electrical(Path('D:/popcalc-offload/phase27-flash-series/electrical-audit/production.net'))
    actual = package.electrical(OUT / 'production.net')
    assert actual == baseline, 'Physical metadata/connectivity changed'
    after = {p: package.sha(package.ROOT / p) for p in parent}
    assert [p for p in parent if parent[p] != after[p]] == [KEY]
    (OUT / 'source-after.json').write_text(json.dumps(after, indent=2))
    report = {'status': 'APPLIED / VERIFIED ANNOTATION ONLY', 'changes': changes,
              'components': len(actual[0]), 'nets': len(actual[1]),
              'memberships': sum(map(len, actual[1].values())),
              'full_physical_metadata_and_connectivity_preserved': True,
              'all_other_protected_sources_unchanged': True,
              'annotation_warning_cleared': True, 'export_command': command,
              'PCB_modified': False, 'physical_tested': False}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    main(parser.parse_args().apply)
