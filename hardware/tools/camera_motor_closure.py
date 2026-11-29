"""Consolidate existing motor studies for review, never production.

This joins four already existing isolated circuits, reconciles their repeated
passives, and checks the *exported* combined netlist. It deliberately leaves
motor supply, force/power permit, actual sensors, GPIOs and the camera raw-head
interface unapproved. A clean ERC is not a motor-safety or integration release.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

from kicad_native import Sheet, cache, children, one, q, sx, tag

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'hardware/rev1/proposals/camera-motor-closure'
CLI = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
PROPOSALS = ROOT / 'hardware/rev1/proposals'
SOURCES = {
    'driver': PROPOSALS / 'phase27-stepper/stepper-review.kicad_sch',
    'logic': PROPOSALS / 'phase27-motor-logic/motor-logic-review.kicad_sch',
    'timer': PROPOSALS / 'phase27-motor-permit/dual-timer/dual-timer-review.kicad_sch',
    'endpoints': PROPOSALS / 'phase27-motor-endpoints/endpoint-review.kicad_sch',
}
# This is an interface consolidation, not a new numbered GPIO assignment.
ALIASES = {
    'DRIVER_DIR_3V3_BOUNDARY': 'DRIVER_DIR',
    'DRIVER_STEP_3V3_BOUNDARY': 'DRIVER_STEP',
    'STBY_3V3_PERMIT_BOUNDARY': 'MOTOR_PERMIT_H',
    'EN_FAULT_OD_INTERLOCK_BOUNDARY': 'FAULT_RAW_OD_N',
    'DRIVER_LOGIC_3V3_REVIEW': 'LOGIC_3V3_REVIEW',
    'PERMIT_LOGIC_3V3_REVIEW': 'LOGIC_3V3_REVIEW',
    'DRIVER_STBY_REQUEST': 'ARM_3V3',
    'DRIVER_DIR_3V3': 'DRIVER_DIR',
    'DRIVER_FAULT_FAST_N': 'FAULT_FAST_N',
}
REMOVED = {
    # Original reference RC appears once in the logic stage.
    'R607': 'Use logic-stage R910, one 18k EN/FAULT pull-up.',
    'C602': 'Use logic-stage C905, one 10nF raw EN/FAULT capacitor.',
    'R608': 'Use timer R1006, one final-permit pull-down.',
    'R609': 'Use logic-stage R905, one driver STEP pull-down.',
    'R610': 'Use logic-stage R906, one driver DIR pull-down.',
    'R1004': 'Use logic-stage R907, one ARM/request pull-down.',
    'R1205': 'Use logic-stage R906 on the same direction net.',
    'R1208': 'Use timer R1005, one SAFETY_OK_FAST pull-down.',
    'R911': 'Side power button is a separate subsystem; excluded from motor review.',
    'SW901': 'Side power button is a separate subsystem; excluded from motor review.',
}
BLOCK_POSITIONS = {'logic': (0, 0), 'driver': (548.64, 0),
                   'timer': (0, 355.6), 'endpoints': (599.44, 355.6)}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def load_net(path: Path):
    tree = sx.loads(path.read_text(encoding='utf8'))
    nodes = {(str(one(n, 'ref')[1]), str(one(n, 'pin')[1])):
             str(one(net, 'name')[1]).removeprefix('/')
             for net in one(tree, 'nets')[1:] for n in children(net, 'node')}
    components = {str(one(c, 'ref')[1]): c for c in one(tree, 'components')[1:]}
    return nodes, components


def validate_combined(nodes: dict[tuple[str, str], str], components: set[str]) -> None:
    """Reject hazardous joins even if their standalone sheets have clean ERC."""
    expected = {
        ('U601', '1'): 'DRIVER_DIR', ('U601', '2'): 'DRIVER_STEP',
        ('U601', '13'): 'FAULT_RAW_OD_N', ('U601', '14'): 'MOTOR_PERMIT_H',
        ('U601', '6'): 'MOTOR_VS_REVIEW', ('U601', '7'): 'GND', ('U601', '17'): 'GND',
        ('U601', '15'): 'GND', ('U601', '16'): 'GND',
        ('U901', '1'): 'IO_1V8_REVIEW', ('U901', '2'): 'IO_1V8_REVIEW',
        ('U901', '7'): 'IO_1V8_REVIEW', ('U901', '8'): 'GND',
        ('U901', '9'): 'OE_FAST_N', ('U901', '11'): 'FAULT_FAST_N',
        ('U901', '12'): 'ARM_3V3', ('U901', '13'): 'DRIVER_DIR',
        ('U901', '14'): 'DRIVER_STEP', ('U901', '15'): 'LOGIC_3V3_REVIEW',
        ('U901', '16'): 'IO_1V8_REVIEW',
        ('U902', '2'): 'FAULT_RAW_OD_N', ('U902', '4'): 'FAULT_FAST_N',
        ('U903', '2'): 'HOST_TRANSLATE_OE_N', ('U903', '4'): 'OE_FAST_N',
        ('U1001', '1'): 'ARM_3V3', ('U1006', '1'): 'ARM_3V3',
        ('U1001', '3'): 'TIMER_A_SET', ('U1006', '3'): 'TIMER_B_SET',
        ('U1001', '4'): 'TIMER_A_DIV', ('U1006', '4'): 'TIMER_B_DIV',
        ('U1001', '6'): 'WINDOW_A_H', ('U1006', '6'): 'WINDOW_B_H',
        ('U1007', '1'): 'WINDOW_A_H', ('U1007', '2'): 'WINDOW_B_H',
        ('U1007', '4'): 'WINDOW_H',
        ('U1002', '6'): 'SAFETY_OK_FAST', ('U1002', '5'): 'LATCH_PERMIT',
        ('U1005', '1'): 'ARM_3V3', ('U1005', '3'): 'LATCH_PERMIT',
        ('U1005', '4'): 'MOTOR_PERMIT_H', ('U1005', '6'): 'WINDOW_H',
        ('U1201', '6'): 'UP_CLEAR_H', ('U1201', '4'): 'DOWN_CLEAR_H',
        ('U1202', '1'): 'UP_CLEAR_H', ('U1202', '3'): 'DOWN_CLEAR_H',
        ('U1202', '6'): 'DRIVER_DIR', ('U1202', '4'): 'DIRECTION_CLEAR_H',
        ('U1203', '1'): 'DIRECTION_CLEAR_H', ('U1203', '3'): 'FAULT_FAST_N',
        ('U1203', '6'): 'POWER_FORCE_OK_FAST_H', ('U1203', '4'): 'SAFETY_OK_FAST',
        ('R910', '1'): 'LOGIC_3V3_REVIEW', ('R910', '2'): 'FAULT_RAW_OD_N',
        ('C905', '1'): 'FAULT_RAW_OD_N', ('C905', '2'): 'GND',
        ('R1006', '1'): 'MOTOR_PERMIT_H', ('R1006', '2'): 'GND',
        ('R1207', '1'): 'POWER_FORCE_OK_FAST_H', ('R1207', '2'): 'GND',
    }
    for node, net in expected.items():
        assert nodes.get(node) == net, (node, nodes.get(node), net)
    assert not (set(REMOVED) & components), 'Duplicate/irrelevant passives reintroduced'
    assert nodes['U601', '14'] != nodes['U901', '12'], 'Direct ARM-to-STBY bypass'
    assert nodes['U601', '13'] != nodes['U901', '11'], 'Raw RC fault must be conditioned'
    assert nodes['U1001', '3'] != nodes['U1006', '3'], 'Independent SET networks merged'
    assert nodes['U1001', '4'] != nodes['U1006', '4'], 'Independent DIV networks merged'
    # The missing source must remain an explicitly external, passive boundary.
    boundary_members = {node for node, net in nodes.items() if net == 'POWER_FORCE_OK_FAST_H'}
    # KiCad excludes nonphysical X1302 from this PCB-format netlist. Therefore
    # no physical source exists: only the gate input and default-inhibit pull.
    assert boundary_members == {('U1203', '6'), ('R1207', '1')}, boundary_members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=Path('D:/popcalc-offload/camera-motor-closure-20261026'))
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    DEST.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, command):
        result = subprocess.run(list(map(str, command)), cwd=ROOT, capture_output=True,
                                text=True, encoding='utf8', errors='replace')
        (out / (name + '.log')).write_text(result.stdout + result.stderr, encoding='utf8')
        commands.append({'name': name, 'command': list(map(str, command)),
                         'returncode': result.returncode})
        dump(out / 'commands.json', commands)
        assert result.returncode == 0, (name, result.stderr)

    # Other workers can edit other production sheets. This worker writes none;
    # exact shared PCB, camera sheet, and native Fusion inputs are guarded here.
    protected_paths = [ROOT / 'hardware/popcalc.kicad_pcb',
                       ROOT / 'hardware/schematics/camera.kicad_sch', *SOURCES.values(),
                       ROOT / 'hardware/mechanical/fusion360/Phase26Prototype/native/popcalc_phase26_prototype.f3d',
                       ROOT / 'hardware/mechanical/fusion360/Phase27Prototype/native/popcalc_phase27_review.f3d']
    protected = {p.relative_to(ROOT).as_posix(): sha(p) for p in protected_paths}
    w = Sheet('camera-motor-consolidated-review',
              'UNAPPROVED: joined existing motor studies; missing force/power source', 1)
    manifest = []
    mapped_expected = {}
    all_components = set()
    for group, source in SOURCES.items():
        run(group + '-netlist', [CLI, 'sch', 'export', 'netlist', '-o', out / (group + '.net'), source])
        source_nodes, source_components = load_net(out / (group + '.net'))
        tree = sx.loads(source.read_text(encoding='utf8'))
        for symbol in children(one(tree, 'lib_symbols'), 'symbol'):
            cache[str(symbol[1])] = copy.deepcopy(symbol)
        originals = {str(p[2]): s for s in children(tree, 'symbol')
                     for p in children(s, 'property') if p[1] == 'Reference'}
        dx, dy = BLOCK_POSITIONS[group]
        for ref, component in source_components.items():
            if ref.startswith(('#', 'X')) or ref in REMOVED:
                continue
            assert ref not in all_components, ref
            all_components.add(ref)
            original = originals[ref]
            props = {str(p[1]): str(p[2]) for p in children(original, 'property')}
            libid = str(one(original, 'lib_id')[1])
            pos = one(original, 'at')
            pinmap = {pin: (None if net.startswith('unconnected-') else ALIASES.get(net, net))
                      for (r, pin), net in source_nodes.items() if r == ref}
            # No-connect pins must remain explicitly unconnected, rather than
            # quietly disappearing from the reconstituted native symbol.
            for sub in children(cache[libid], 'symbol'):
                for pin in children(sub, 'pin'):
                    pinmap.setdefault(str(one(pin, 'number')[1]), None)
            x, y = float(pos[1]) + dx, float(pos[2]) + dy
            rprop = next(p for p in children(original, 'property') if p[1] == 'Reference')
            rp = one(rprop, 'at')
            newpins = w.symbol(libid, ref, props['Value'], x, y,
                               footprint=props.get('Footprint', ''), mpn=props.get('MPN'),
                               refpos=(float(rp[1]) + dx, float(rp[2]) + dy))
            # The driver's adjacent ground and exposed-pad legs need one label
            # to remain readable. Replace their two net labels with one link.
            # Connectivity is checked after native export, not inferred here.
            if ref == 'U601':
                w.connect(newpins, {p: net for p, net in pinmap.items() if p != '17'})
                ep = (newpins['17'][0], newpins['17'][1] + 5.08)
                gnd = (newpins['7'][0], newpins['7'][1] + 5.08)
                w.wire(newpins['17'][:2], ep); w.wire(ep, gnd)
            else:
                w.connect(newpins, pinmap)
            manifest.append({'reference': ref, 'source_group': group,
                             'source_file': source.relative_to(ROOT).as_posix(),
                             'value': props['Value'], 'MPN': props.get('MPN', 'UNSELECTED'),
                             'footprint': props.get('Footprint', ''), 'production_approved': False})
            for pin, net in pinmap.items():
                if net is not None:
                    mapped_expected[ref, pin] = net

    boundary_sets = [
        ('X1301', 1041.4, 76.2, ['HOST_STEP', 'HOST_DIR', 'HOST_STBY_REQUEST',
                                 'HOST_FAULT_N', 'HOST_TRANSLATE_OE_N', 'GND']),
        ('X1302', 1041.4, 139.7, ['IO_1V8_REVIEW', 'LOGIC_3V3_REVIEW',
                                  'MOTOR_VS_REVIEW', 'POWER_FORCE_OK_FAST_H', 'GND']),
        ('X1303', 1041.4, 203.2, ['COIL_A1', 'COIL_A2', 'COIL_B1', 'COIL_B2']),
    ]
    for ref, x, y, nets in boundary_sets:
        w.component('Connector_Generic:Conn_01x' + str(len(nets)).zfill(2), ref,
                    'NONPHYSICAL / MISSING QUALIFIED EXTERNAL SOURCE', x, y,
                    {str(i + 1): net for i, net in enumerate(nets)}, footprint='',
                    refpos=(x - 22.86, y - 25.4))
    for i, obj in enumerate(w.objects):
        if any('(reference "' + ref + '"' in obj for ref, *_ in boundary_sets):
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    for i, net in enumerate(['GND', 'IO_1V8_REVIEW', 'LOGIC_3V3_REVIEW', 'MOTOR_VS_REVIEW']):
        w.component('power:PWR_FLAG', '#FLG13' + str(i), 'PWR_FLAG', 965.2 + i * 45.72, 289.56,
                    {'1': net}, footprint='')
    w.text('ISOLATED CONSOLIDATION ONLY. Existing driver + translator + dual-timer + NC-endpoint studies joined for review.\n'
           'No motor, raw-camera connector, GPIO mapping, rail, endpoint part or production circuit is approved.\n'
           'POWER_FORCE_OK_FAST_H has NO IMPLEMENTED SOURCE. A pull-down gives inhibit; do not tie HIGH.\n'
           'ARM is a request. Only MOTOR_PERMIT_H reaches driver STBY. Fault RC reaches translator via Schmitt buffer.\n'
           'Separate IO, logic and motor rail boundaries do not constitute a qualified power-sequencing policy.',
           30.48, 302.26, 1.5)
    w.text('KNOWN LIMITS: common logic/rail failures, shorted NC contacts, sensor/motor selection, reset/brownout, loaded edges,\n'
           'force/obstruction, stopping distance, inductive energy, dynamic flex and power-off holding remain unqualified.\n'
           'Dual LTC6993-1 timers cannot be cleared: immediate re-arm receives the remaining overlap, not a fresh window.\n'
           'Do not multiply duplicate pulls/RC parts or bypass the latch when integrating. PCB/Fusion/production untouched.',
           30.48, 777.24, 1.5)
    sheet = DEST / 'motor-consolidated-review.kicad_sch'
    header = (f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") '
              '(paper "A0") (title_block (title "UNAPPROVED motor cross-sheet closure review") '
              '(date "2026-10-26") (rev "REVIEW ONLY")))')
    # Header above closes the title block and root; append inside the root.
    sheet.write_text(header[:-1] + ' (lib_symbols ' + ''.join(sx.dumps(s) for s in w.libs.values()) + ')\n'
                     + '\n'.join(w.objects) + ' (embedded_fonts no))\n', encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    dump(DEST / 'motor-consolidated-review.kicad_pro', project)
    # Embed the exact existing local symbols and preserve the two local land
    # tables by referencing their original review libraries, without copying CAD.
    custom_symbols = []
    for libid, symbol in w.libs.items():
        libname, name = libid.split(':', 1)
        if libname in ['power', 'Device', 'Driver_Motor', 'Switch', 'Connector_Generic']:
            continue
        local = copy.deepcopy(symbol)
        local[1] = name
        custom_symbols.append(local)
    # Each custom library name maps to the same local file; symbol names are
    # unique across the three existing review libraries.
    names = sorted({s.split(':', 1)[0] for s in w.libs if s.split(':', 1)[0]
                    not in ['power', 'Device', 'Driver_Motor', 'Switch', 'Connector_Generic']})
    (DEST / 'motor-closure.kicad_sym').write_text(
        '(kicad_symbol_lib (version 20241229) (generator "eeschema") '
        + ''.join(sx.dumps(s) for s in custom_symbols) + ')\n', encoding='utf8')
    (DEST / 'sym-lib-table').write_text('(sym_lib_table (version 7) '
        + ''.join(f'(lib (name {q(n)}) (type "KiCad") (uri "${{KIPRJMOD}}/motor-closure.kicad_sym") '
                  '(options "") (descr "Existing unapproved review symbols"))' for n in names) + ')\n', encoding='utf8')
    (DEST / 'fp-lib-table').write_text('(fp_lib_table (version 7) '
        '(lib (name "MotorLogicReview") (type "KiCad") '
        '(uri "${KIPRJMOD}/../phase27-motor-logic/MotorLogicReview.pretty") '
        '(options "") (descr "Unapproved existing TI example lands")))\n', encoding='utf8')
    run('combined-netlist', [CLI, 'sch', 'export', 'netlist', '-o', out / 'combined.net', sheet])
    nodes, components = load_net(out / 'combined.net')
    for node, net in mapped_expected.items():
        assert nodes.get(node) == net, ('Consolidation changed source pin', node, nodes.get(node), net)
    validate_combined(nodes, set(components))
    run('combined-erc', [CLI, 'sch', 'erc', '--format', 'json', '-o', out / 'erc.json', sheet])
    expanded = out / 'expanded'
    expanded.mkdir(exist_ok=True)
    shutil.copy2(sheet, expanded / sheet.name)
    expanded_project = copy.deepcopy(project)
    for category in ['single_global_label', 'four_way_junction', 'simulation_model_issue', 'footprint_filter']:
        expanded_project['erc']['rule_severities'][category] = 'warning'
    dump(expanded / 'motor-consolidated-review.kicad_pro', expanded_project)
    for name in ['sym-lib-table', 'fp-lib-table']:
        (expanded / name).write_text((DEST / name).read_text(encoding='utf8').replace(
            '${KIPRJMOD}', DEST.as_posix()), encoding='utf8')
    run('combined-erc-expanded', [CLI, 'sch', 'erc', '--format', 'json', '-o',
                                  out / 'erc-expanded.json', expanded / sheet.name])
    run('combined-svg', [CLI, 'sch', 'export', 'svg', '-o', out / 'svg', sheet])
    violations = [v for s in json.loads((out / 'erc.json').read_text(encoding='utf8'))['sheets']
                  for v in s['violations']]
    assert not violations, violations
    expanded_violations = [v for s in json.loads((out / 'erc-expanded.json').read_text(encoding='utf8'))['sheets']
                           for v in s['violations']]
    # These source studies intentionally leave many physical lands unselected.
    # Report that limitation rather than inventing lands or claiming strict ERC
    # is clean. Any different strict violation must still stop this generator.
    unassigned_land_warnings = [v for v in expanded_violations
        if v['severity'] == 'warning' and v['type'] == 'footprint_filter'
        and v['description'].startswith('Assigned footprint () doesn\'t match footprint filters')]
    assert len(unassigned_land_warnings) == len(expanded_violations), expanded_violations
    run('integration-tests', [sys.executable, Path(__file__).with_name('camera_motor_closure_test.py'),
                              '--netlist', out / 'combined.net'])
    with (DEST / 'combined-study-bom.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=list(manifest[0]))
        writer.writeheader(); writer.writerows(manifest)
    dump(DEST / 'interface-contract.json', {
        'status': 'UNAPPROVED ISOLATED CIRCUIT; NOT PRODUCTION READY',
        'selected_camera': 'Seeed 114992267 IMX219-77 raw replacement head',
        'selected_camera_numbered_connector_pinout': None,
        'Pi_reference_head_pinout_is_selected_head_pinout': False,
        'selected_motor': None,
        'modeled_motor_envelopes': ['generic 6x12x6 mm', 'DM06202R013028 6x15.15x6 mm reservation'],
        'motor_driver_candidate': 'STSPIN220, not adopted',
        'aliases_applied': ALIASES, 'removed_duplicate_or_unrelated_parts': REMOVED,
        'mapped_physical_pin_memberships': len(mapped_expected), 'physical_candidate_parts': len(manifest),
        'source_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in SOURCES.values()},
        'boundaries_not_implemented': ['numbered host GPIOs and IO-domain budget', 'actual motor/coils/current/rail',
            'independent power-good and obstruction/force permit', 'qualified NC endpoint sensors/harness',
            'sleep/reset/partial-power and timer-idle handshake', 'selected raw-camera pinout, rails, clock and moving flex'],
        'physical_tested': False, 'production_adopted': False,
    })
    assert all(sha(ROOT / name) == digest for name, digest in protected.items()), 'Protected input changed'
    dump(out / 'results.json', {'result': 'ISOLATED CONNECTIVITY/ERC PASS; INTEGRATION STILL BLOCKED',
        'ERC_errors': 0, 'ERC_warnings': 0, 'expanded_ERC_errors': 0,
        'expanded_ERC_warnings': len(expanded_violations),
        'expanded_ERC_warning_reason': 'Unassigned review footprints; no lands invented',
        'source_pin_memberships_preserved': len(mapped_expected),
        'physical_candidate_parts': len(manifest), 'removed_duplicate_or_unrelated_parts': REMOVED,
        'protected_sha256': protected, 'physical_tested': False, 'production_adopted': False,
        'independent_force_power_source_implemented': False,
        'review_file_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
            [sheet, DEST / 'motor-closure.kicad_sym', DEST / 'interface-contract.json', Path(__file__),
             Path(__file__).with_name('camera_motor_closure_test.py')]},
        'integration_tests': {'unittest_methods': 9, 'steady_endpoint_cases': 32,
                              'rejected_wiring_mutations': 18,
                              'additional_rejected_changes': ['invented force source', 'duplicate STBY pull'],
                              'model': 'Ideal event/static logic; no analog, force or hardware validation'}})
    print(json.dumps({'ERC': [0, 0], 'preserved_pins': len(mapped_expected),
                      'study_parts': len(manifest), 'production_ready': False, 'output': str(out)}))


if __name__ == '__main__':
    main()
