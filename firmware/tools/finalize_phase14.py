"""Verify retained Phase 14 evidence and inventory local changes; never builds/flashes."""
from pathlib import Path
import csv
import datetime
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
FIRMWARE = ROOT / 'firmware'
EVIDENCE = FIRMWARE / 'validation/phase14'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise SystemExit(message)


def main():
    baseline = json.loads((EVIDENCE / 'baseline-sources.json').read_text())
    inventory = []
    candidates = set(baseline)
    for directory in ('components', 'main', 'host', 'tests', 'tools'):
        candidates.update(str(p.relative_to(ROOT)).replace('\\', '/')
                          for p in (FIRMWARE / directory).rglob('*')
                          if p.is_file() and '__pycache__' not in p.parts)
    candidates.update(('README.md', 'firmware/README.md', 'firmware/CMakeLists.txt',
                       'firmware/sdkconfig.diagnostics', 'hardware/docs/display-qualification.md'))
    candidates.update(str(p.relative_to(ROOT)).replace('\\', '/')
                      for pattern in ('firmware/docs/*phase14*.md', 'hardware/docs/*phase14*.md',
                                      'firmware/docs/display-driver-status.md', 'docs/phase14-handover.md')
                      for p in ROOT.glob(pattern))
    for name in sorted(candidates):
        path = ROOT / name
        require(path.exists(), f'Baseline file missing: {name}')
        current = digest(path)
        if name not in baseline or current != baseline[name]:
            inventory.append({'path': name, 'status': 'modified' if name in baseline else 'added or outside baseline hash scope',
                              'sha256': current})
    with (EVIDENCE / 'file-inventory.csv').open('w', newline='', encoding='utf8') as stream:
        writer = csv.DictWriter(stream, fieldnames=['path', 'status', 'sha256'])
        writer.writeheader()
        writer.writerows(inventory)

    checks = {}
    for kind, count in (('native', 1081), ('ubsan', 1081)):
        output = (EVIDENCE / f'native/{kind}.log').read_text(encoding='utf8')
        require(f'PASS {count} assertions' in output, f'{kind} result missing')
        checks[kind] = count
    require('100% tests passed' in (EVIDENCE / 'native/ctest.log').read_text(), 'CTest result missing')
    for category, names in {
        'native': ('native', 'ubsan', 'cmake', 'ctest'),
        'live': ('preview_test', 'phase11_preview_test', 'phase12_preview_test', 'reference'),
        'acceptance': ('process', 'host-modes'),
    }.items():
        for name in names:
            require(json.loads((EVIDENCE / category / f'{name}.json').read_text())['returncode'] == 0,
                    f'{category}/{name} failed')
    process = json.loads((EVIDENCE / 'process/results.json').read_text())
    require(process['status'] == 'PASS' and process['checks'] == 19, 'Process acceptance failed')
    benchmarks = json.loads((EVIDENCE / 'performance/render-quiet.json').read_text())
    require(len(benchmarks['records']) == 13, 'Benchmark records incomplete')
    require('"checks": 39' in (EVIDENCE / 'acceptance/process.log').read_text(), '39-check result missing')
    require('PASS 15' in (EVIDENCE / 'acceptance/host-modes.log').read_text(), '15-check result missing')
    for name, fragment in (('preview_test', '"assertions": 68'), ('phase11_preview_test', 'PASS 24'),
                           ('phase12_preview_test', 'PASS 66'), ('reference', '"reference_checks": 65')):
        require(fragment in (EVIDENCE / 'live' / f'{name}.log').read_text(), f'{name} count missing')
    builds = []
    for profile in ('rev3', 'legacy', 'rev3-diagnostics'):
        metadata = json.loads((FIRMWARE / f'validation/idf-{profile}.json').read_text())
        require(metadata['status'] == 'PASS' and not metadata['flashed'], f'{profile} build failed')
        for name, expected in metadata['source_sha256'].items():
            require(digest(FIRMWARE / name) == expected, f'Build source drift: {name}')
        binary = FIRMWARE / f'build-{profile}/popcalc.bin'
        require(digest(binary) == metadata['binary_sha256'], f'{profile} binary drift')
        builds.append({k: metadata[k] for k in ('profile', 'diagnostics', 'binary_bytes', 'binary_sha256', 'status')})
    hardware = json.loads((EVIDENCE / 'hardware-integrity.json').read_text())
    require(hardware['native_files_unchanged'] == 64, 'CAD integrity result missing')
    result = {
        'status': 'PASS: retained evidence and source/artifact hashes verified',
        'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'checks': dict(checks, ctest='1/1', inherited_live=158, inherited_process=39,
                       host_modes=15, reference_comparisons=65, new_process=19),
        'builds': builds, 'inventory_files': len(inventory),
        'asan': 'SKIPPED: existing Windows Zig runtime linker limitation; no compatible alternative found',
        'native_cad_files_unchanged': 64, 'physical_execution': False, 'flashed': False,
        'scope': 'Windows native tests and ESP32-P4 cross-compilation; not hardware qualification',
    }
    (EVIDENCE / 'final-validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
