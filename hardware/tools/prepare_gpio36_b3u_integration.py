"""Prepare and validate a guarded GPIO36 B3U production integration patch.

Default mode stages copies only. --apply is an explicit opt-in and first makes
recoverable snapshots; production PCB and Fusion artifacts are hash-guarded.
"""
from pathlib import Path
import argparse
import copy
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import uuid

import sexpdata as sx

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/gpio36-b3u-production-integration-20261026')
SOURCE = ROOT / 'hardware/schematics/processor.kicad_sch'
ROOT_SCH = ROOT / 'hardware/popcalc.kicad_sch'
BOMS = [ROOT / 'hardware/rev1/bom.csv', ROOT / 'hardware/docs/prototype-bom.csv']
FOOTPRINT_SRC = ROOT / 'hardware/rev1/proposals/phase27-side-button/b3u-3000p-candidate/libraries/Omron_B3U.pretty/SW_SPST_B3U-3000P.kicad_mod'
FOOTPRINT_DST = ROOT / 'hardware/libraries/footprints/popcalc.pretty/SW_Omron_B3U-3000P_0.8x1.7.kicad_mod'
FOOTPRINT_ID = 'popcalc:SW_Omron_B3U-3000P_0.8x1.7'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
OMRON_URL = 'https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf'
YAGEO_2K2 = 'RC0603FR-072K2L'
YAGEO_330 = 'RC0603FR-07330RL'
YAGEO_CAP = 'CC0603KRX7R7BB104'
PADS = {'R86': '2k2 pull-up', 'R87': '330R contact limiter', 'C48': '100nF debounce/edge capacitor', 'SW54': 'B3U side switch'}
TAG = lambda n: str(n[0]) if isinstance(n, list) and n else ''
ONE = lambda n, k: next(v for v in n if TAG(v) == k)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(label, args, cwd, logdir):
    p = subprocess.run([str(x) for x in args], cwd=cwd, capture_output=True,
                       text=True, encoding='utf8', errors='replace')
    (logdir / (label + '.log')).write_text(p.stdout + p.stderr, encoding='utf8')
    assert p.returncode == 0, (label, p.stderr)


def netpins(path):
    tree = sx.loads(Path(path).read_text(encoding='utf8'))
    return {(ONE(n, 'ref')[1], str(ONE(n, 'pin')[1])): ONE(net, 'name')[1]
            for net in ONE(tree, 'nets')[1:] for n in net if TAG(n) == 'node'}


def get_refs(tree):
    return {str(ONE(p, 'value')[1]) for s in tree if TAG(s) == 'symbol'
            for p in [ONE(s, 'property')] if p[1] == 'Reference'}


def insert_property(sym, key, value, x, y):
    sym.append(sx.loads(f'(property {json.dumps(key)} {json.dumps(value)} '
                        f'(at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))'))


def patch_processor(source, staged_source):
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    from kicad_native import Sheet
    tree = sx.loads(source.read_text(encoding='utf8'))
    root_uuid = str(ONE(tree, 'uuid')[1])
    pin63_xy = (241.3, 77.47)  # derived from U1B placement and embedded pin-63 definition
    nc = [n for n in tree if TAG(n) == 'no_connect' and
          tuple(ONE(n, 'at')[1:3]) == pin63_xy]
    assert len(nc) == 1, 'Guard: expected exactly the existing GPIO36 pad-63 NC marker'
    assert not any(str(p[2]) in {'SW54', 'R86', 'R87', 'C48'} for s in tree if TAG(s) == 'symbol'
                   for p in s if TAG(p) == 'property' and p[1] == 'Reference')
    tree.remove(nc[0])
    w = Sheet('gpio36_b3u_20261026', 'GPIO36 side button integration proposal', 1)
    w.id = root_uuid

    # Use module I/O-bank +3V3 and ground. All nodes use ordinary sheet labels;
    # the GPIO36 label is on the actual pad-63 coordinate after removing its NC.
    w.label('SIDE_POWER_REQUEST_N', pin63_xy, right=True)
    w.component('Device:R', 'R86', '2.2k 1% PULL-UP', 292.1, 127.0,
                {'1': '+3V3', '2': 'SIDE_POWER_REQUEST_N'},
                footprint='Resistor_SMD:R_0603_1608Metric', mpn=YAGEO_2K2,
                refpos=(282.0, 117.0))
    w.component('Device:C', 'C48', '100nF 16V X7R', 320.04, 127.0,
                {'1': 'SIDE_POWER_REQUEST_N', '2': 'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric', mpn=YAGEO_CAP,
                refpos=(329.0, 119.0))
    w.component('Switch:SW_Push', 'SW54', 'B3U-3000P / SIDE-ACTUATED NO',
                355.6, 127.0,
                {'1': 'SIDE_POWER_REQUEST_N', '2': 'BUTTON_TO_R87'},
                footprint=FOOTPRINT_ID, mpn='B3U-3000P',
                refpos=(345.0, 118.0))
    w.component('Device:R', 'R87', '330R 1% SERIES', 355.6, 157.48,
                {'1': 'BUTTON_TO_R87', '2': 'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric', mpn=YAGEO_330,
                refpos=(365.0, 147.0))
    w.text('100nF / 2.2k filters edges/noise only; not full switch-bounce suppression (Omron max 5ms).\n'
           'Firmware should debounce at least 5ms plus margin; 10-20ms is a candidate to validate.\n'
           'This proposal does not claim existing firmware is wired/enabled for the request.\n'
           'Keep separate internal service-OFF; GPIO36 is Light-sleep request/wake study only.',
           276.86, 187.96, 1.0)
    # Add auditable source fields to each staged component instance.
    extra = [sx.loads(x) for x in w.objects]
    for sym in [n for n in extra if TAG(n) == 'symbol']:
        ref = next(p[2] for p in sym if TAG(p) == 'property' and p[1] == 'Reference')
        insert_property(sym, 'Manufacturer', 'Omron' if ref == 'SW54' else 'Yageo',
                        0, 0)
        if ref == 'SW54':
            insert_property(sym, 'Datasheet', OMRON_URL, 0, 0)
        else:
            mpn = {'R86': YAGEO_2K2, 'R87': YAGEO_330, 'C48': YAGEO_CAP}[ref]
            insert_property(sym, 'Datasheet',
                            'https://www.yageogroup.com/component-documentation/download/specsheet/' + mpn,
                            0, 0)
    def all_uuids(node):
        if isinstance(node, list):
            for child in node:
                if TAG(child) == 'uuid':
                    yield str(child[1])
                yield from all_uuids(child)
    existing_uuids = set(all_uuids(tree))
    added_uuids = set(all_uuids(extra))
    assert existing_uuids.isdisjoint(added_uuids), 'Guard: generated UUID collision with existing processor sheet'
    existing_refs = {str(p[2]) for s in tree if TAG(s) == 'symbol'
                     for p in s if TAG(p) == 'property' and p[1] == 'Reference'}
    added_refs = {str(p[2]) for s in extra if TAG(s) == 'symbol'
                  for p in s if TAG(p) == 'property' and p[1] == 'Reference'}
    assert len(added_refs) == 4 and not (existing_refs & added_refs), 'Guard: duplicate production component reference'
    libs = ONE(tree, 'lib_symbols')
    for lib in w.libs.values():
        if not any(TAG(x) == 'symbol' and x[1] == lib[1] for x in libs):
            libs.append(lib)
    tree.extend(extra)
    staged_source.write_text(sx.dumps(tree) + '\n', encoding='utf8')
    return pin63_xy


def patch_bom(source, target):
    with source.open(newline='', encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    headers = list(rows[0])
    refs = {r['reference'] for r in rows}
    assert not (refs & set(PADS)), 'Guard: one or more proposed references already occur in BOM'
    template = copy.deepcopy(next(r for r in rows if r['reference'] == 'R8'))
    entries = [
        ('SW54', 'Omron B3U-3000P side-actuated momentary switch', 'B3U-3000P', FOOTPRINT_ID,
         OMRON_URL, 'DRAFT GPIO36 light-sleep/wake request; module pad63; mechanical reach/fit and module thresholds unqualified'),
        ('R86', '2.2k 1% GPIO36 pull-up', YAGEO_2K2, 'Resistor_SMD:R_0603_1608Metric',
         'https://www.yageogroup.com/component-documentation/download/specsheet/' + YAGEO_2K2,
         '1% passive; validate actual module I/O bank rail and GPIO thresholds'),
        ('R87', '330R 1% side-switch contact series limiter', YAGEO_330, 'Resistor_SMD:R_0603_1608Metric',
         'https://www.yageogroup.com/component-documentation/download/specsheet/' + YAGEO_330,
         '1% passive; switch contact current limited; prototype electrical/assembly checks pending'),
        ('C48', '100nF 16V X7R GPIO36 request-node capacitor', YAGEO_CAP, 'Capacitor_SMD:C_0603_1608Metric',
         'https://www.yageogroup.com/component-documentation/download/specsheet/' + YAGEO_CAP,
         'Nominal capacitance; tolerance/bias and startup timing not fully qualified'),
    ]
    for ref, desc, mpn, fp, url, status in entries:
        row = copy.deepcopy(template)
        row.update(reference=ref, quantity='1', description=desc,
                   manufacturer_part_number=mpn, footprint=fp,
                   supplier='DigiKey UK' if ref == 'SW54' else 'Manufacturer/distributor RFQ; no order',
                   indicative_unit_price='£0.88 (26 Oct 2026)' if ref == 'SW54' else 'UNKNOWN',
                   availability='27,813 in stock (26 Oct 2026)' if ref == 'SW54' else 'NOT CONFIRMED',
                   datasheet=url, verification_status=status,
                   approved_alternatives='NONE APPROVED', board='main')
        rows.append(row)
    with target.open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=headers); writer.writeheader(); writer.writerows(rows)


def renamed_footprint():
    tree = sx.loads(FOOTPRINT_SRC.read_text(encoding='utf8'))
    assert TAG(tree) == 'footprint'
    tree[1] = FOOTPRINT_ID.split(':')[1]
    pads = [(str(p[1]), float(ONE(p, 'at')[1]), float(ONE(p, 'at')[2]),
             float(ONE(p, 'size')[1]), float(ONE(p, 'size')[2]))
            for p in tree if TAG(p) == 'pad']
    assert sorted(pads, key=lambda p: p[1]) == [('2', -1.7, 0.0, 0.8, 1.7),
                                                 ('1', 1.7, 0.0, 0.8, 1.7)]
    return sx.dumps(tree) + '\n'


def stage_and_prove(before, stage):
    # Build the project hierarchy in a disposable isolated directory. No source
    # production files are edited by default mode.
    def copy_project(dest):
        hw = dest / 'hardware'; (hw / 'schematics').mkdir(parents=True)
        shutil.copy2(ROOT_SCH, hw / 'popcalc.kicad_sch')
        shutil.copy2(ROOT / 'hardware/popcalc.kicad_pro', hw / 'popcalc.kicad_pro')
        for p in (ROOT / 'hardware/schematics').glob('*.kicad_sch'):
            shutil.copy2(p, hw / 'schematics' / p.name)
        shutil.copytree(ROOT / 'hardware/libraries/footprints/popcalc.pretty',
                        hw / 'libraries/footprints/popcalc.pretty')
        shutil.copytree(ROOT / 'hardware/libraries/symbols', hw / 'libraries/symbols')
        (hw / 'fp-lib-table').write_text('''(fp_lib_table
  (lib (name "popcalc") (type "KiCad") (uri "${KIPRJMOD}/libraries/footprints/popcalc.pretty") (options "") (descr "Local project footprints")))
''', encoding='utf8')
        (hw / 'sym-lib-table').write_text('''(sym_lib_table
  (lib (name "popcalc") (type "KiCad") (uri "${KIPRJMOD}/libraries/symbols/popcalc.kicad_sym") (options "") (descr "Local project symbols")))
''', encoding='utf8')
        return hw
    before_hw = copy_project(stage / 'before')
    hw = copy_project(stage / 'after')
    proc = hw / 'schematics/processor.kicad_sch'
    pin63_xy = patch_processor(proc, proc)
    for src in BOMS:
        patch_bom(src, stage / src.name)
    promoted = renamed_footprint()
    (stage / 'promoted-footprint.kicad_mod').write_text(promoted, encoding='utf8')
    (hw / 'libraries/footprints/popcalc.pretty/SW_Omron_B3U-3000P_0.8x1.7.kicad_mod').write_text(promoted, encoding='utf8')
    net_before, net_after = stage / 'before.net', stage / 'after.net'
    logdir = stage / 'logs'; logdir.mkdir()
    # Baseline and proposal must run under identical local library tables.
    run('net-before', [K, 'sch', 'export', 'netlist', '-o', net_before, before_hw / 'popcalc.kicad_sch'], before_hw, logdir)
    run('net-after', [K, 'sch', 'export', 'netlist', '-o', net_after, hw / 'popcalc.kicad_sch'], hw, logdir)
    a, b = netpins(net_before), netpins(net_after)
    expected_added = {('SW54', '1'), ('SW54', '2'), ('R86', '1'), ('R86', '2'),
                      ('R87', '1'), ('R87', '2'), ('C48', '1'), ('C48', '2')}
    all_before_refs = {ref for ref, _ in a}
    assert not (all_before_refs & set(PADS)), 'Guard: proposed references are already used in the full native project netlist'
    assert set(b) - set(a) == expected_added, (set(b) - set(a), expected_added)
    assert not (set(a) - set(b))
    changes = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
    assert changes == {('U1', '63'): (a['U1', '63'], '/Processor/SIDE_POWER_REQUEST_N')}, changes
    assert 'unconnected-(U1B-GPIO36-Pad63)' in a['U1', '63']
    assert b['U1', '63'] == b['R86', '2'] == b['C48', '1'] == b['SW54', '1'] == '/Processor/SIDE_POWER_REQUEST_N'
    assert b['SW54', '2'] == b['R87', '1'] == '/Processor/BUTTON_TO_R87'
    assert b['R87', '2'] == b['C48', '2'] == 'GND'
    assert b['R86', '1'] == '+3V3'
    parsed_after = sx.loads(net_after.read_text(encoding='utf8'))
    comps = {str(ONE(c, 'ref')[1]): c for c in ONE(parsed_after, 'components')[1:] if TAG(c) == 'comp'}
    expected_parts = {'SW54': ('B3U-3000P', FOOTPRINT_ID),
                      'R86': (YAGEO_2K2, 'Resistor_SMD:R_0603_1608Metric'),
                      'R87': (YAGEO_330, 'Resistor_SMD:R_0603_1608Metric'),
                      'C48': (YAGEO_CAP, 'Capacitor_SMD:C_0603_1608Metric')}
    for ref, (mpn, footprint) in expected_parts.items():
        comp = comps[ref]
        props = {str(ONE(p, 'name')[1]): str(ONE(p, 'value')[1])
                 for p in comp if TAG(p) == 'property'}
        assert props.get('MPN') == mpn, (ref, props)
        assert str(ONE(comp, 'footprint')[1]) == footprint, (ref, comp)

    # Default and expanded ERC on before/after trees with the same local tables.
    def configure_expanded(proj):
        cfg = json.loads(proj.read_text(encoding='utf8'))
        for key in ('footprint_filter', 'single_global_label', 'four_way_junction', 'simulation_model_issue'):
            cfg['erc']['rule_severities'][key] = 'warning'
        proj.write_text(json.dumps(cfg, indent=2), encoding='utf8')
    expanded_before_hw = stage / 'before-expanded/hardware'
    expanded_after_hw = stage / 'after-expanded/hardware'
    shutil.copytree(before_hw, expanded_before_hw)
    shutil.copytree(hw, expanded_after_hw)
    expanded_before = expanded_before_hw / 'popcalc.kicad_pro'
    expanded_after = expanded_after_hw / 'popcalc.kicad_pro'
    configure_expanded(expanded_before); configure_expanded(expanded_after)
    reports = {}
    for label, base in [('before', before_hw), ('after', hw),
                        ('before-expanded', expanded_before_hw), ('after-expanded', expanded_after_hw)]:
        report_path = stage / (label + '-erc.json')
        run(label + '-erc', [K, 'sch', 'erc', '--format', 'json', '-o', report_path,
                             base / 'popcalc.kicad_sch'], base, logdir)
        data = json.loads(report_path.read_text(encoding='utf8'))
        reports[label] = [v for sh in data['sheets'] for v in sh['violations']]
    def counts(violations):
        return {'errors': sum(v.get('severity') == 'error' for v in violations),
                'warnings': sum(v.get('severity') == 'warning' for v in violations)}
    def fingerprint(v):
        return (v.get('severity'), v.get('type'), v.get('description'),
                tuple(sorted(i.get('description', '') for i in v.get('items', []))))
    from collections import Counter
    new_default = Counter(map(fingerprint, reports['after'])) - Counter(map(fingerprint, reports['before']))
    new_expanded = Counter(map(fingerprint, reports['after-expanded'])) - Counter(map(fingerprint, reports['before-expanded']))
    assert counts(reports['after'])['errors'] == 0
    assert counts(reports['after-expanded'])['errors'] == 0
    assert not new_default, new_default
    assert not new_expanded, new_expanded
    return {'before_pin_memberships': len(a), 'after_pin_memberships': len(b),
            'removed_pin_assignments': {f'{r}.{p}': a[r, p] for r, p in a if (r, p) == ('U1', '63')},
            'added_pin_assignments': {f'{r}.{p}': b[r, p] for r, p in b if r in {'SW54', 'R86', 'R87', 'C48'}},
            'all_other_existing_pin_nets_unchanged': True,
            'pin63_nc_to_gpio36_transition_only': True,
            'erc_default_before': counts(reports['before']),
            'erc_default_after': counts(reports['after']),
            'erc_expanded_before': counts(reports['before-expanded']),
            'erc_expanded_after': counts(reports['after-expanded']),
            'new_default_violations': dict(new_default),
            'new_expanded_violations': dict(new_expanded),
            'pad63_source': {'sheet': 'processor.kicad_sch', 'pin': 63, 'coordinate': pin63_xy},
            'mechanical_qualified': False}


def main(apply=False):
    OUT.mkdir(parents=True, exist_ok=True)
    # Exact before-state guards capture the artifacts that this patch must not
    # touch and protect against applying to an unexpectedly changed schematic.
    pcb = ROOT / 'hardware/popcalc.kicad_pcb'
    assert sha(pcb) == 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e', 'Guard: canonical PCB differs from reviewed baseline.'
    fusion = [p for phase in ('Phase26*', 'Phase27*')
              for p in (ROOT / 'hardware/mechanical/fusion360').glob(phase)
              if p.is_dir() for p in p.rglob('*.f3d')]
    protected = [pcb, *fusion]
    protected_hashes = {str(p.relative_to(ROOT)): sha(p) for p in protected}
    pcb_key = next(k for k in protected_hashes if k.replace('\\', '/').endswith('hardware/popcalc.kicad_pcb'))
    assert protected_hashes[pcb_key].lower() == 'ef1d6da0fee85824aff4cd2791104d94faa49d4c32f9577fe09e25dbfc90f26e'
    baseline = {str(p.relative_to(ROOT)): sha(p) for p in [SOURCE, ROOT_SCH, *BOMS]}
    stage = OUT / ('stage-' + uuid.uuid4().hex[:8])
    stage.mkdir(parents=True)
    result = stage_and_prove(ROOT, stage)
    if apply:
        assert not (OUT / 'rollback').exists(), 'Guard: rollback folder already exists; inspect prior attempt.'
        assert not FOOTPRINT_DST.exists(), 'Guard: shared-library footprint destination already exists.'
        for rel in baseline:
            p = ROOT / rel
            assert sha(p) == baseline[rel], 'Guard: source changed during review: ' + rel
        backup = OUT / 'rollback'
        for p in [SOURCE, *BOMS]:
            dest = backup / p.relative_to(ROOT); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)
        fbackup = backup / FOOTPRINT_DST.relative_to(ROOT); fbackup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FOOTPRINT_SRC, fbackup)
        try:
            shutil.copy2(stage / 'after/hardware/schematics/processor.kicad_sch', SOURCE)
            for p in BOMS:
                shutil.copy2(stage / p.name, p)
            shutil.copy2(stage / 'promoted-footprint.kicad_mod', FOOTPRINT_DST)
            assert {str(p.relative_to(ROOT)): sha(p) for p in protected} == protected_hashes, 'Guard: protected PCB/Fusion content changed during apply.'
        except Exception:
            for p in [SOURCE, *BOMS]:
                shutil.copy2(backup / p.relative_to(ROOT), p)
            if FOOTPRINT_DST.exists():
                FOOTPRINT_DST.unlink()
            raise
        result['production_applied'] = True
    result.update({'status': 'STAGED PATCH PROVED; production untouched unless explicitly run with --apply',
                   'stage_path': str(stage),
                   'source_baseline_sha256': baseline,
                   'protected_pcb_fusion_sha256': protected_hashes,
                   'production_applied': bool(apply)})
    # Default invocation is the only mode intended for this review turn.
    (OUT / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Apply staged proposal to production sources after snapshots')
    main(parser.parse_args().apply)
