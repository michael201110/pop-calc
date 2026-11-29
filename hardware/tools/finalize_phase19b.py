"""Validate Phase19B evidence and refresh indexes. Never edits CAD sources.

Run after verify_phase19b.ps1. Diagnostic ERC copies must also be refreshed
after schematic edits. Open parity and electrical blockers remain explicit.
"""
from pathlib import Path
import collections
import csv
import hashlib
import json
import shutil
import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
H = ROOT / 'hardware'
V = H / 'validation/phase19b'
tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
one = lambda x, k: next(y for y in x if tag(y) == k)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text(encoding='utf8'))

before = read(V / 'before-hashes.json')
assert sha(H / 'popcalc.kicad_pcb') == before['hardware/popcalc.kicad_pcb']
assert sha(H / 'popcalc.kicad_pro') == before['hardware/popcalc.kicad_pro']
assert read(V / 'regression.json')['status'] == 'PASS'
assert read(V / 'audit.json')['PCB_unchanged']

counts = {}
for name, expected in [('erc-before', 170), ('erc-final', 150),
                       ('erc-diagnostic-before', 178), ('erc-diagnostic-final', 156)]:
    data = read(V / (name + '.json'))
    items = [i for s in data['sheets'] for i in s['violations']]
    assert len(items) == expected and all(i['severity'] == 'warning' for i in items)
    counts[name] = dict(collections.Counter(i['type'] for i in items))
# The diagnostic report is meaningful only if its source and local libs match.
snapshot = V / 'erc-diagnostic-final'
for p in [H / 'popcalc.kicad_sch', *list((H / 'schematics').glob('*.kicad_sch')),
          *list((H / 'libraries').rglob('*'))]:
    if p.is_file():
        assert sha(p) == sha(snapshot / p.relative_to(H)), p

net = sx.loads((V / 'final.net').read_text(encoding='utf8'))
components = {one(c, 'ref')[1]: c for c in one(net, 'components')[1:]}
index = read(H / 'rev1/connectivity.json')
assert set(components) == set(index) and len(index) == 200
nodes = {}
for n in one(net, 'nets')[1:]:
    for z in n:
        if tag(z) == 'node':
            key = (one(z, 'ref')[1], str(one(z, 'pin')[1]))
            assert key not in nodes
            nodes[key] = one(n, 'name')[1]
for ref, comp in components.items():
    footprint = next((x[1] for x in comp if tag(x) == 'footprint'), '')
    assert index[ref]['footprint'] == footprint
    assert index[ref]['value'] == one(comp, 'value')[1]
    assert index[ref]['pins'] == {p: name for (r, p), name in nodes.items() if r == ref}

with (V / 'footprint-pad-audit.csv').open(newline='', encoding='utf8') as f:
    coverage = list(csv.DictReader(f))
assert len(coverage) == 200
assert sum(r['load_status'].startswith('LOADED') for r in coverage) == 189
assert sum(r['load_status'] == 'UNASSIGNED' for r in coverage) == 11
assert not any(r['load_status'].startswith('BLOCKED') for r in coverage)

drc = read(V / 'pcb-drc.json')
assert len(drc['violations']) == 0 and len(drc['unconnected_items']) == 341
assert collections.Counter(x['type'] for x in drc['schematic_parity']) == {
    'missing_footprint': 50, 'net_conflict': 2}
fixture = read(V / 'footprint-fixture-drc.json')
assert not fixture['violations'] and not fixture['unconnected_items']

current = H / 'rev1/validation'
for source, dest in [('final.net', 'current.net'), ('erc-final.json', 'erc.json'),
                     ('erc-diagnostic-final.json', 'erc-all-categories.json'),
                     ('pcb-drc.json', 'drc-main.json'), ('regression.json', 'netlist-audit.json')]:
    shutil.copy2(V / source, current / dest)
audit = read(current / 'audit.json')
audit.update({'footprints_assigned': 189, 'unassigned': 11,
              'pad_nets_checked': 486, 'pad_nets_matching': 484,
              'pending_PCB_net_updates': ['U1 pad27', 'U1 pad28'],
              'source_of_current_results': 'hardware/validation/phase19b/',
              'classification': 'DESIGN IN PROGRESS; user-owned unrouted placement proposal'})
audit['boards']['main']['schematic_parity'] = 52
(current / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n', encoding='utf8')

paths = set(before)
for p in (V / 'before-docs').glob('*'):
    paths.add('hardware/docs/' + p.name)
paths.update(['README.md', 'hardware/README.md', 'docs/phase19b-handover.md'])
paths.update(str(p.relative_to(ROOT)).replace('\\', '/') for p in (H / 'docs').glob('phase19b-*.md'))
paths.update('hardware/docs/' + n for n in ['footprint-qualification.md', 'phase19-schematic-closure.md',
    'phase19-erc-cleanup.md', 'phase19-tracker-update.md'])
paths.update(str(p.relative_to(ROOT)).replace('\\', '/') for p in (H / 'tools').glob('*phase19b*'))
paths.update('hardware/libraries/footprints/popcalc.pretty/' + n for n in [
    'MicroSD_GCT_MEM2085-00-115-00-A.kicad_mod', 'L_Coilcraft_XFL4020_4x4mm.kicad_mod'])
paths.update('hardware/rev1/' + n for n in ['reference-reconciliation.csv', 'unassigned-footprints.csv',
    'validation/audit.json', 'validation/current.net', 'validation/erc.json',
    'validation/erc-all-categories.json', 'validation/drc-main.json', 'validation/netlist-audit.json'])
records = []
for name in sorted(paths):
    p = ROOT / name
    if not p.is_file():
        continue
    digest = sha(p)
    old = before.get(name)
    doc_before = V / 'before-docs' / p.name
    if old is None and name.startswith('hardware/docs/') and doc_before.exists():
        old = sha(doc_before)
    records.append({'path': name, 'sha256': digest, 'bytes': p.stat().st_size,
                    'checkpoint_sha256': old,
                    'status': ('unchanged' if digest == old else 'modified') if old else
                    'created or updated; no pre-edit hash captured'})
evidence = [{'path': str(p.relative_to(ROOT)).replace('\\', '/'), 'sha256': sha(p),
             'bytes': p.stat().st_size} for p in sorted(V.iterdir())
            if p.is_file() and p.name != 'final-manifest.json']
report = {'date': '2026-10-21', 'scope': 'Phase19B electrical partial closure; no physical validation',
          'ERC_types': counts, 'sources_and_reports': records, 'evidence_files': evidence,
          'untracked_repository': True, 'PCB_unchanged': True, 'project_settings_unchanged': True,
          'pending_PCB_sync': ['U1/27', 'U1/28'], 'physical_tests': False,
          'manifest_limits': 'Only captured checkpoints support before/after hashes; unchanged entries are retained for provenance.'}
(V / 'final-manifest.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
print(json.dumps({'status': 'PASS within documented partial-closure scope',
                  'sources_and_reports': len(records), 'evidence_files': len(evidence),
                  'ERC': '0 errors /150 warnings', 'diagnostic_ERC': '0 errors /156 warnings',
                  'PCB_pending_sync': 2, 'manufacturing': 'BLOCKED'}, indent=2))
