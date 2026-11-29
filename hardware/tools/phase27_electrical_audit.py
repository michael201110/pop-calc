"""Read-only production electrical baseline; diagnostic rule edits occur on a copy.

Run from the repository with normal Python (sexpdata installed). KiCad's bundled
Python performs native board/land loading. No schematic or board is saved.
"""
from pathlib import Path
import collections
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys

H = Path(__file__).resolve().parents[1]
R = H.parent
POWER_ANNOTATIONS = '--power-annotations' in sys.argv
FLASH_SERIES = '--flash-series' in sys.argv or POWER_ANNOTATIONS
FLASH_PULLUPS = '--flash-pullups' in sys.argv or FLASH_SERIES
DISCHARGE_PARTS = '--discharge-parts' in sys.argv or FLASH_PULLUPS
RESISTOR_PARTS = '--resistor-parts' in sys.argv or DISCHARGE_PARTS
KEY_PULLUPS = '--key-pullups' in sys.argv or RESISTOR_PARTS
APPROVED_J1 = '--approved-j1' in sys.argv or KEY_PULLUPS
CURRENT = '--current' in sys.argv or APPROVED_J1
V = Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit') if FLASH_PULLUPS else Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit') if DISCHARGE_PARTS else Path('D:/popcalc-offload/phase27-resistor-parts/electrical-audit') if RESISTOR_PARTS else Path('D:/popcalc-offload/phase27-key-pullups/electrical-audit') if KEY_PULLUPS else H / ('validation/phase27-j1-approved' if APPROVED_J1 else
         'validation/phase27-current' if CURRENT else 'validation/phase27-electrical')
if FLASH_SERIES: V = Path('D:/popcalc-offload/phase27-flash-series/electrical-audit')
if POWER_ANNOTATIONS: V = Path('D:/popcalc-offload/phase27-power-annotations/electrical-audit')
K = Path(os.environ.get('POP_CALC_KICAD_BIN',
    r'C:/Users/michael/AppData/Local/Programs/KiCad/10.0/bin'))


def write(name, value):
    (V / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native():
    import pcbnew as pcb
    board = pcb.LoadBoard(str(H / 'popcalc.kicad_pcb'))
    data = json.loads((V / 'connectivity.json').read_text(encoding='utf8'))
    lib = K.parent / 'share/kicad/footprints'
    rows = []
    for ref, item in sorted(data.items()):
        fp = None
        if item['footprint']:
            library, name = item['footprint'].split(':', 1)
            directory = H / 'libraries/footprints/popcalc.pretty' if library == 'popcalc' else lib / (library + '.pretty')
            fp = pcb.FootprintLoad(str(directory), name)
        numbers = {p.GetNumber() for p in fp.Pads()} if fp else set()
        missing = set(item['pins']) - numbers
        status = 'UNASSIGNED' if not item['footprint'] else 'LOADED / PIN COVERAGE ONLY' if fp and not missing else 'BLOCKED'
        rows.append(dict(reference=ref, footprint=item['footprint'], status=status,
            missing_symbol_pins=';'.join(sorted(missing)), native_pads=';'.join(sorted(numbers))))
    with (V / 'footprint-pad-audit.csv').open('w', encoding='utf8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tracks = list(board.GetTracks())
    footprints = list(board.GetFootprints())
    board_refs = {f.GetReference() for f in footprints}
    with (V / 'board-footprints.csv').open('w', encoding='utf8', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['reference', 'value', 'footprint', 'x_mm', 'y_mm', 'rotation_deg', 'production_reference'])
        for footprint in sorted(footprints, key=lambda f: f.GetReference()):
            ident = footprint.GetFPID()
            writer.writerow([footprint.GetReference(), footprint.GetValue(),
                str(ident.GetLibNickname()) + ':' + str(ident.GetLibItemName()),
                pcb.ToMM(footprint.GetPosition().x), pcb.ToMM(footprint.GetPosition().y),
                footprint.GetOrientationDegrees(), footprint.GetReference() in data])
    write('native.json', dict(kicad=pcb.GetBuildVersion(), copper_layers=board.GetCopperLayerCount(),
        thickness_mm=pcb.ToMM(board.GetDesignSettings().GetBoardThickness()),
        board_footprints=len(list(board.GetFootprints())), tracks=len(tracks),
        vias=sum(isinstance(t, pcb.PCB_VIA) for t in tracks), zones=len(list(board.Zones())),
        outline_items=sum(d.GetLayer() == pcb.Edge_Cuts for d in board.GetDrawings()),
        loaded_pin_coverage=sum(x['status'].startswith('LOADED') for x in rows),
        unassigned=[x['reference'] for x in rows if x['status'] == 'UNASSIGNED'],
        blocked=[x['reference'] for x in rows if x['status'] == 'BLOCKED'],
        production_refs_present_on_board=sorted(set(data) & board_refs),
        production_refs_absent_from_board=sorted(set(data) - board_refs),
        board_refs_absent_from_production=sorted(board_refs - set(data)),
        note='Loading and pin coverage do not establish manufacturer land or mounted-height qualification.'))


def main():
    import sexpdata as sx
    V.mkdir(parents=True, exist_ok=True)
    protected = [*H.glob('*.kicad_*'), H / 'fp-lib-table', H / 'sym-lib-table',
        *list((H / 'schematics').glob('*.kicad_sch')),
        *[p for p in (H / 'libraries').rglob('*') if p.is_file()]]
    protected = [p for p in protected if p.is_file()]
    before = {str(p.relative_to(R)).replace('\\', '/'): sha(p) for p in protected}
    baseline = V / 'source-before.json'
    if not baseline.exists():
        write('source-before.json', before)
    else:
        assert json.loads(baseline.read_text()) == before, 'Production changed since the Phase27 baseline; inspect before replacing evidence.'
    commands = []

    def run(label, command):
        result = subprocess.run([str(x) for x in command], cwd=R, capture_output=True, text=True,
            encoding='utf8', errors='replace')
        (V / (label + '.log')).write_text(result.stdout + result.stderr, encoding='utf8')
        commands.append(dict(label=label, command=[str(x) for x in command], returncode=result.returncode))
        write('commands.json', commands)
        if result.returncode:
            raise RuntimeError(label + ' failed; see log')

    cli = K / 'kicad-cli.exe'
    run('netlist', [cli, 'sch', 'export', 'netlist', '-o', V / 'production.net', H / 'popcalc.kicad_sch'])
    run('erc-default', [cli, 'sch', 'erc', '--format', 'json', '-o', V / 'erc-default.json', H / 'popcalc.kicad_sch'])
    # Project-configured disabled categories are enabled only in this isolated copy.
    expanded = V / 'expanded'
    copy_items = [H / 'popcalc.kicad_sch', H / 'popcalc.kicad_pro', H / 'fp-lib-table', H / 'sym-lib-table',
        *list((H / 'schematics').glob('*.kicad_sch')),
        *[p for p in (H / 'libraries').rglob('*') if p.is_file()]]
    for source in copy_items:
        dest = expanded / source.relative_to(H)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
    project = json.loads((expanded / 'popcalc.kicad_pro').read_text())
    extra = ['single_global_label', 'four_way_junction', 'simulation_model_issue', 'footprint_filter']
    for key in extra:
        project['erc']['rule_severities'][key] = 'warning'
    (expanded / 'popcalc.kicad_pro').write_text(json.dumps(project, indent=2) + '\n')
    run('erc-expanded', [cli, 'sch', 'erc', '--format', 'json', '-o', V / 'erc-expanded.json', expanded / 'popcalc.kicad_sch'])
    for label, sheet in [('flash-review', H / 'rev1/proposals/phase23b/photo-flash-review.kicad_sch'),
                         ('display-review', H / 'rev1/proposals/phase23d/display-review.kicad_sch')]:
        run(label, [cli, 'sch', 'erc', '--format', 'json', '-o', V / (label + '-erc.json'), sheet])
    run('pcb-drc', [cli, 'pcb', 'drc', '--format', 'json', '--schematic-parity',
        '-o', V / 'pcb-drc.json', H / 'popcalc.kicad_pcb'])
    tag = lambda x: str(x[0]) if isinstance(x, list) and x else ''
    one = lambda x, key: next(v for v in x if tag(v) == key)

    def parse(path):
        root = sx.loads(path.read_text(encoding='utf8'))
        comps = {one(c, 'ref')[1]: c for c in one(root, 'components')[1:]}
        nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1]
            for net in one(root, 'nets')[1:] for n in net if tag(n) == 'node'}
        return root, comps, nodes

    root, comps, nodes = parse(V / 'production.net')
    connection = {}
    for ref, comp in sorted(comps.items()):
        connection[ref] = dict(value=one(comp, 'value')[1],
            footprint=next((v[1] for v in comp if tag(v) == 'footprint'), ''),
            pins={pin: net for (r, pin), net in nodes.items() if r == ref})
    write('connectivity.json', connection)
    reference = H / ('validation/phase27-integration/flash/production2.net' if CURRENT else
                     'validation/phase23d/production.net')
    prior_root, prior_comps, prior_nodes = parse(reference)
    signature = lambda cs: {r: (one(c, 'value')[1], next((x[1] for x in c if tag(x) == 'footprint'), '')) for r, c in cs.items()}
    expected_signature = signature(prior_comps)
    if APPROVED_J1:
        assert expected_signature['J1'] == ('USB-C 16P (MPN TBD)', '')
        expected_signature['J1'] = ('USB4105-GF-A',
            'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal')
    equal = nodes == prior_nodes and signature(comps) == expected_signature
    assert equal, 'Connectivity differs from the recorded reference; inspect the delta rather than accepting it.'
    # A net is not a closed connection across an open physical jumper.
    same = lambda *pins: len({nodes[p] for p in pins}) == 1
    assert same(('U2', '4'), ('R3', '2'), ('JP1', '1'))
    assert same(('R3', '1'), ('U2', '10'))
    assert same(('JP1', '2'), ('U2', '8'))
    assert nodes['JP1', '1'] != nodes['JP1', '2']
    charging = dict(hardware_disabled_as_drawn=True, condition='JP1 remains open/unfitted; R3 biases active-low CE to OUT.',
        CE_net=nodes['U2', '4'], R3_value=connection['R3']['value'], jumper_value=connection['JP1']['value'],
        jumper_separate_nets=[nodes['JP1', '1'], nodes['JP1', '2']],
        physically_verified=False, charger_qualified=False,
        warning='Shorting JP1 enables charging. This test does not qualify the battery, TS, input limits, layout or thermal behaviour.')
    write('charging.json', charging)
    libparts = {(one(lp, 'lib')[1], one(lp, 'part')[1]): lp for lp in one(root, 'libparts')[1:]}
    source = one(comps['U1'], 'libsource')
    module = libparts[one(source, 'lib')[1], one(source, 'part')[1]]
    pins = {str(one(p, 'num')[1]): one(p, 'name')[1] for p in one(module, 'pins')[1:]}
    proposed = {'27': 'FLASH_CLK (GPIO12)', '28': 'FLASH_MOSI (GPIO13)',
        '61': 'FLASH_MISO (GPIO34)', '81': 'FLASH_CS_N (GPIO53)', '76': 'SIDE_POWER_REQUEST_N (GPIO48)'}
    internal = {'16', '21', '82', '88'}
    rows = []
    for pad, name in sorted(pins.items(), key=lambda x: int(x[0])):
        if not name.startswith('GPIO'):
            continue
        net = nodes.get(('U1', pad), '')
        status = 'LIVE ASSIGNED' if net and not net.startswith('unconnected-') else 'NC ON CARRIER; module-internal reservation' if pad in internal else 'NC ON CARRIER'
        rows.append(dict(module_pad=pad, pin_name=name, production_net=net, status=status,
            proposal_not_integrated=proposed.get(pad, '')))
    with (V / 'gpio-allocation.csv').open('w', encoding='utf8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    assigned_flash = {'27':'FLASH_CLK', '28':'FLASH_MOSI', '61':'FLASH_MISO', '81':'FLASH_CS_N'}
    for pad in proposed:
        if CURRENT and pad in assigned_flash:
            assert nodes['U1', pad] == assigned_flash[pad], ('Flash GPIO differs', pad, nodes['U1', pad])
        else:
            assert nodes['U1', pad].startswith('unconnected-'), 'Proposed GPIO is occupied: ' + pad
    run('native', [K / 'python.exe', Path(__file__), '--native'] +
        (['--power-annotations'] if POWER_ANNOTATIONS else ['--flash-series'] if FLASH_SERIES else ['--flash-pullups'] if FLASH_PULLUPS else ['--discharge-parts'] if DISCHARGE_PARTS else ['--resistor-parts'] if RESISTOR_PARTS else ['--key-pullups'] if KEY_PULLUPS else ['--approved-j1'] if APPROVED_J1 else ['--current'] if CURRENT else []))

    def erc(name):
        result = json.loads((V / name).read_text())
        items = [v for sheet in result['sheets'] for v in sheet['violations']]
        return dict(severity={level: sum(v['severity'] == level for v in items) for level in ('error', 'warning')},
            types=dict(collections.Counter(v['type'] for v in items)))

    after = {name: sha(R / name) for name in before}
    assert before == after, 'Protected production file changed during audit'
    write('source-after.json', after)
    drc = json.loads((V / 'pcb-drc.json').read_text())
    native_result = json.loads((V / 'native.json').read_text())
    write('audit.json', dict(status='READ-ONLY BASELINE PASS; DESIGN IN PROGRESS',
        production_components=len(comps), pin_memberships=len(nodes), nets=len(one(root, 'nets')) - 1,
        connectivity_identical_to_phase23d=equal if not CURRENT else False,
        connectivity_reference=str(reference.relative_to(R)),
        connectivity_identical_to_reference=nodes == prior_nodes and signature(comps) == signature(prior_comps),
        connectivity_matches_approved_expected=equal,
        reference_annotation_exception='J1 value/footprint only; owner approved connector only' if APPROVED_J1 else None,
        electrical_nodes_identical_to_reference=nodes == prior_nodes,
        protected_files=len(before), protected_files_unchanged=True,
        pcb_sha256_before=before['hardware/popcalc.kicad_pcb'], pcb_sha256_after=after['hardware/popcalc.kicad_pcb'],
        default_ERC=erc('erc-default.json'), expanded_ERC=erc('erc-expanded.json'), expanded_categories=extra,
        flash_review_ERC=erc('flash-review-erc.json'), display_review_ERC=erc('display-review-erc.json'),
        PCB_DRC=dict(violations=len(drc['violations']),
            violation_types=dict(collections.Counter(x['type'] for x in drc['violations'])),
            unconnected_items=len(drc['unconnected_items']), schematic_parity=len(drc['schematic_parity'])),
        native=native_result, charging=charging, GPIO_proposals_still_unconnected=not CURRENT,
        flash_integrated=CURRENT, physical_tests_run=False, layout_changed=False))
    print((V / 'audit.json').read_text())


if __name__ == '__main__':
    if '--native' in sys.argv:
        native()
    else:
        main()
