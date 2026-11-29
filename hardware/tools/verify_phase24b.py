"""Validate the saved Phase24B evidence and preserve an exact local file manifest."""
from pathlib import Path
import ast
import hashlib
import json
from PIL import Image

repo = Path(__file__).resolve().parents[2]
base = repo / 'hardware/mechanical/fusion360/Phase24Camera'
work = base / 'phase24b'
validation = repo / 'hardware/validation/phase24b'
baseline = json.loads((validation / 'baseline.json').read_text(encoding='utf8'))
checks = []
for name, expected in baseline['protected'].items():
    actual = hashlib.sha256((repo / name).read_bytes()).hexdigest()
    checks.append({'path': name, 'expected': expected, 'actual': actual, 'unchanged': actual == expected})
assert all(x['unchanged'] for x in checks), 'A protected KiCad file changed; inspect without restoring user work.'
backup = base / 'native/phase24_before_24b.f3d'
assert hashlib.sha256(backup.read_bytes()).hexdigest() == baseline['archive_sha256']

poses = []
for name in ['sweep-00-20.json', 'sweep-21-40.json', 'sweep-41-60.json']:
    poses += json.loads((work / name).read_text(encoding='utf8'))
assert len(poses) == 61 and [r['index'] for r in poses] == list(range(61))
assert not any(p['hits'] for p in poses)
assert all(abs(p['camera_bbox_mm'][1] - (.4 - p['travel_mm'])) < 1e-5 for p in poses)
service = json.loads((work / 'service.json').read_text(encoding='utf8'))
assert sum(len(x['samples']) for x in service) == 35
assert not any(p['hits'] for x in service for p in x['samples'])
measure = json.loads((work / 'measurements.json').read_text(encoding='utf8'))
assert not measure['errors'] and measure['fully_constrained_rectangles'] == measure['rectangular_sketches'] == 77
reopen = json.loads((work / 'reopen-validation.json').read_text(encoding='utf8'))
assert reopen['native_reopen_passed'] and not reopen['errors']
assert reopen['sampled_clearance_bodies'] == 61
for p in list(work.rglob('*.py')) + [base / 'phase24_common.py', Path(__file__)]:
    ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))

frames = [Image.open(p).convert('RGB') for p in sorted((work / 'views').glob('motion-[0-9][0-9].png'))]
assert len(frames) == 13
frames[0].save(work / 'views/camera-motion-24b.gif', save_all=True, append_images=frames[1:],
               duration=[650] + [160] * 5 + [650] + [160] * 5 + [650], loop=0, optimize=True)
for f in frames:
    f.close()

preservation = {'all_unchanged': True, 'protected_files': len(checks),
                'baseline_native_archive_preserved': True, 'checks': checks}
(validation / 'preservation-check.json').write_text(json.dumps(preservation, indent=2) + '\n', encoding='utf8')

readme = base / 'README.md'
text = readme.read_text(encoding='utf8')
if not text.startswith('# Current working model: Phase24B'):
    text = ('# Current working model: Phase24B\n\n'
            'The working archive has been refined in place:64 parameters,38 top-level occurrences,479 timeline items. '
            'See `phase24b/README.md` and `docs/phase24b-handover.md` for current results. '
            'The original44-parameter archive is preserved as `native/phase24_before_24b.f3d`. '
            'The Phase24 baseline instructions below are historical; do not rerun its constructors on the refined model.\n\n' + text)
    readme.write_text(text, encoding='utf8')
root_readme = repo / 'hardware/mechanical/fusion360/README.md'
text = root_readme.read_text(encoding='utf8')
if 'Phase24B refinement' not in text:
    text += ('\n## Phase24B refinement\n\nThe existing camera assembly now has a removable keeper/cap, constrained rectangles, '
             'commercial motor-envelope studies and61 sampled flex-clearance bodies. '
             'See `Phase24Camera/phase24b/README.md` and `docs/phase24b-handover.md`. '
             'Battery clearance and final part qualification remain blocked.\n')
    root_readme.write_text(text, encoding='utf8')
handover = repo / 'docs/phase24b-handover.md'
text = handover.read_text(encoding='utf8')
text = text.replace('Final native archive/reopen validation is recorded in the accompanying JSON;',
                    'The updated native archive was saved, reopened in Fusion2705.1.30 and driven0→6→12→0mm;')
text = text.replace('The completed archive must reopen with those counts and61 sampled clearance bodies before final handover.',
                    'The final archive reopened with those counts and all61 sampled clearance bodies intact, with no feature warnings or errors. The two old motor-lip features remain intentionally suppressed.')
text = text.replace('AM08202R0150248×14mm', 'AM08202R015024 8×14mm')
text = text.replace('the explicit nested-PCB test also records any substrate clash.',
                    'the explicit nested-PCB test also reports a21.37mm³ substrate clash.')
text = text.replace('The checker tests61 positions at0.2mm intervals,',
                    'The final checker passed61 positions at0.2mm intervals with no unexpected positive-volume interference,')
text = text.replace('These tests address the mechanism with the cartridge accessible outside the shell.',
                    'All35 sampled service positions had no unexpected solid collisions. Required fasteners are assumed released and the named components/cable removed or disconnected; actual threads and tool engagement are not validated. These tests address the mechanism with the cartridge accessible outside the shell.')
text += ('\nValidation limitation: a PowerShell launch failed with an out-of-memory exception before the capture script ran. '
         'The validated Fusion checkpoint remained available; captures and final archive checks completed using cmd.exe. '
         'ERC/DRC and firmware tests were not rerun for this mechanical-only phase. The650 protected KiCad files and original native backup passed hash preservation checks.\n')
handover.write_text(text, encoding='utf8')

paths = list(work.rglob('*')) + list(validation.rglob('*'))
paths += list((base / 'native').glob('*24b*.f3d'))
paths += [base / 'native/popcalc_phase24_camera_review.f3d', base / 'phase24_common.py',
          readme, root_readme, handover, Path(__file__)]
manifest = []
for p in sorted(set(paths)):
    if p.is_file() and '__pycache__' not in p.parts and p.name != 'deliverable-manifest.json':
        manifest.append({'path': p.relative_to(repo).as_posix(), 'bytes': p.stat().st_size,
                         'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
(validation / 'deliverable-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
print(json.dumps({'protected_files_unchanged': len(checks), 'baseline_archive_preserved': True,
                  'operating_samples_passed': len(poses), 'service_samples_passed': 35,
                  'native_archive_reopened': True, 'manifest_entries': len(manifest)}))
