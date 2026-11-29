"""Native isolated maximum-on/fault-latch study. No PCB or production edits.

All parts, timing values and safety-input circuitry remain unapproved. This
implements an electrical review candidate, not a qualified motor safety system.
"""
from pathlib import Path
import copy
import csv
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-motor-permit'
V = P / 'evidence'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
RAIL = 'PERMIT_LOGIC_3V3_REVIEW'
PARTS = {
    'U1001': ('LTC6993IS6-1#TRMPBF', {
        '1': ('TRIG', 'input', 'ARM_3V3'), '2': ('GND', 'power_in', 'GND'),
        '3': ('SET', 'passive', 'TIMER_SET'), '4': ('DIV', 'input', 'TIMER_DIV'),
        '5': ('V+', 'power_in', RAIL), '6': ('OUT', 'output', 'WINDOW_H')}),
    'U1002': ('SN74LVC1G74DCTR', {
        '1': ('CLK', 'input', 'TIMEOUT_RISE'), '2': ('D', 'input', 'GND'),
        '3': ('~{Q}', 'output', None), '4': ('GND', 'power_in', 'GND'),
        '5': ('Q', 'output', 'LATCH_PERMIT'), '6': ('~{CLR}', 'input', 'SAFETY_OK_FAST'),
        '7': ('~{PRE}', 'input', 'PRESET_N'), '8': ('VCC', 'power_in', RAIL)}),
    'U1003': ('SN74LVC1G32DBVR', {
        '1': ('A', 'input', 'ARM_3V3'), '2': ('B', 'input', 'FAULT_H'),
        '3': ('GND', 'power_in', 'GND'), '4': ('Y', 'output', 'PRESET_N'), '5': ('VCC', 'power_in', RAIL)}),
    'U1004': ('SN74LVC2G04DBVR', {
        '1': ('1A', 'input', 'WINDOW_H'), '2': ('GND', 'power_in', 'GND'),
        '3': ('2A', 'input', 'SAFETY_OK_FAST'), '4': ('2Y', 'output', 'FAULT_H'),
        '5': ('VCC', 'power_in', RAIL), '6': ('1Y', 'output', 'TIMEOUT_RISE')}),
    'U1005': ('SN74LVC1G11DBVR', {
        '1': ('A', 'input', 'ARM_3V3'), '2': ('GND', 'power_in', 'GND'),
        '3': ('B', 'input', 'LATCH_PERMIT'), '4': ('Y', 'output', 'MOTOR_PERMIT_H'),
        '5': ('VCC', 'power_in', RAIL), '6': ('C', 'input', 'WINDOW_H')})}
RESISTORS = [
    ('R1001', '100k 1% RSET STUDY', 'TIMER_SET', 'GND'),
    ('R1002', '1M 1% DIV TOP STUDY', RAIL, 'TIMER_DIV'),
    ('R1003', '887k 1% DIV BOTTOM STUDY', 'TIMER_DIV', 'GND'),
    ('R1004', '47k ARM DEFAULT-OFF STUDY', 'ARM_3V3', 'GND'),
    ('R1005', '4.7k OPEN INPUT = INHIBIT STUDY', 'SAFETY_OK_FAST', 'GND'),
    ('R1006', '4.7k PERMIT DEFAULT-OFF STUDY', 'MOTOR_PERMIT_H', 'GND')]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def validate_nodes(nodes):
    for ref, (_, pins) in PARTS.items():
        for number, (_, _, net) in pins.items():
            if net is not None:
                assert nodes[ref, number] == net, (ref, number)
    for ref, _, n1, n2 in RESISTORS:
        assert (nodes[ref, '1'], nodes[ref, '2']) == (n1, n2), ref
    for i in range(1, 6):
        assert nodes['C100' + str(i), '1'] == RAIL
        assert nodes['C100' + str(i), '2'] == 'GND'


def timing():
    nominal = 2097152 * (100000 / 50000) * 1e-6
    corners = []
    for top in (1e6 * .99, 1e6 * 1.01):
        for bottom in (887000 * .99, 887000 * 1.01):
            ratio = bottom / (top + bottom)
            assert .46875 - .015 <= ratio <= .46875 + .015
            assert top * bottom / (top + bottom) <= 500000
            corners.append({'top_ohm': top, 'bottom_ohm': bottom, 'ratio': ratio})
    return {'nominal_window_s': nominal,
            'screened_min_s': nominal * .99 * .97,
            'screened_max_s': nominal * 1.01 * 1.03,
            'timer_full_temperature_accuracy_used_percent': 3,
            'RSET_initial_tolerance_percent': 1,
            'DIVCODE': 7, 'N_DIV': 2097152, 'POL': 0,
            'divider_initial_tolerance_corners': corners,
            'limits': 'Initial resistor tolerance and timer full-temperature bound only. Resistor TCR/aging, start/propagation delays, rail faults and actual load qualification are not included.'}


def main():
    from kicad_native import Sheet, cache, sx, one, children
    V.mkdir(parents=True, exist_ok=True)
    protected = json.loads((ROOT / 'hardware/validation/phase27-current/source-after.json').read_text())
    assert all(sha(ROOT / path) == digest for path, digest in protected.items())
    local_symbols = []
    for ref, (mpn, pins) in PARTS.items():
        name = ref + '_' + mpn.split('#')[0].replace('-', '_')
        lib = 'MotorPermitReview:' + name
        # One complete IC body shows every physical pin. No hidden power units.
        half = (len(pins) + 1) // 2
        h = 2.54 * (half + 1)
        text = ''
        for index, (number, (label, kind, _)) in enumerate(pins.items()):
            left = index < half
            x = -15.24 if left else 15.24
            y = (half - 1) * 2.54 - (index if left else index - half) * 5.08
            text += f'(pin {kind} line (at {x} {y} {0 if left else 180}) (length 5.08) (name "{label}" (effects (font (size 1 1)))) (number "{number}" (effects (font (size 1 1)))))'
        symbol = sx.loads(f'''(symbol "{lib}" (pin_names (offset .5)) (in_bom yes) (on_board yes)
           (property "Reference" "U" (at 0 {h+5} 0) (effects (font (size 1 1))))
           (property "Value" "{mpn}" (at 0 {h+2} 0) (effects (font (size 1 1))))
           (property "Footprint" "" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
           (symbol "{name}_0_1" (rectangle (start -10.16 {h}) (end 10.16 {-h}) (stroke (width 0) (type default)) (fill (type background))))
           (symbol "{name}_1_1" {text}))''')
        cache[lib] = symbol
        local = copy.deepcopy(symbol); local[1] = name; local_symbols.append(local)
    (P / 'motor-permit-review.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "popcalc_review") ' + ''.join(sx.dumps(x) for x in local_symbols) + ')\n')
    (P / 'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "MotorPermitReview") (type "KiCad") (uri "${KIPRJMOD}/motor-permit-review.kicad_sym") (options "") (descr "Unapproved motor maximum-on candidate")))\n')
    w = Sheet('phase27-motor-permit-review', 'MOTOR MAXIMUM-ON / FAULT-LATCH CANDIDATE ONLY', 1)
    positions = [(96.52, 66.04), (208.28, 66.04), (327.66, 66.04), (96.52, 127), (208.28, 127)]
    for (ref, (mpn, pins)), (x, y), symbol in zip(PARTS.items(), positions, local_symbols):
        lib = 'MotorPermitReview:' + symbol[1]
        w.component(lib, ref, mpn + ' CANDIDATE', x, y, {n: spec[2] for n, spec in pins.items()},
                    footprint='', mpn=mpn, refpos=(x - 27.94, y - 24.13))
    for ref, x, y, nets in [
        ('X1001', 375.92, 121.92, ['ARM_3V3', 'SAFETY_OK_FAST', RAIL, 'GND']),
        ('X1002', 375.92, 154.94, ['MOTOR_PERMIT_H', 'GND'])]:
        w.component('Connector_Generic:Conn_01x0' + str(len(nets)), ref, 'NONPHYSICAL BOUNDARY', x, y,
                    {str(i + 1): net for i, net in enumerate(nets)}, footprint='', refpos=(x - 24.13, y - 12.7))
    for i, item in enumerate(w.objects):
        if any('(reference "' + ref + '"' in item for ref in ('X1001', 'X1002')):
            w.objects[i] = item.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    passives = RESISTORS + [('C100' + str(i), '100nF LOCAL BYPASS / MPN PENDING', RAIL, 'GND') for i in range(1, 6)]
    for i, (ref, val, n1, n2) in enumerate(passives):
        x = 38.1 + i % 6 * 63.5; y = 185.42 + i // 6 * 38.1
        w.component('Device:R' if ref[0] == 'R' else 'Device:C', ref, val, x, y,
                    {'1': n1, '2': n2}, footprint='', refpos=(x, y - 12.7))
    for i, net in enumerate(('GND', RAIL)):
        w.component('power:PWR_FLAG', '#FLG100' + str(i), 'PWR_FLAG', 304.8 + i * 50.8, 226.06, {'1': net}, footprint='')
    w.text('UNAPPROVED CANDIDATE. No production, PCB, GPIO, motor, sensor or power-enable connection is implemented.\nARM must be a qualified3.3V-domain signal. SAFETY_OK_FAST must be clean/fast and LOW for any relevant hazard.\nU1001 is -1 NON-RETRIGGERABLE, not -2. Nominal4.194304s; initial1% RSET and full-temperature3% timer screen up to4.363335s.\nU1002 latches a fault while ARM remains HIGH; returning healthy cannot restart it. Timeout clocks D=0.\nNo footprint is assigned: native land/height, sourcing/price, TCR, rail/reset/supervisor and transient qualification remain open.', 20.32, 248.92, 1.05)
    w.text('STBY = ARM AND LATCH_PERMIT AND WINDOW_H; replace direct STBY request only after explicit approval.\nThis does not sense obstruction or limit force. The independent sensor/endpoint/power-good aggregation is NOT IMPLEMENTED.\nOPEN RSET can leave WINDOW HIGH indefinitely: NOT a sole fault-tolerant maximum-on protection.\nSingle-IC short/stuck-output faults are not tolerated. No functional-safety or physical qualification is claimed.\nAsynchronous-control recovery and propagation races, including disarmed PRE/CLR transitions, require analysis/scope validation.', 20.32, 274.32, 1.05)
    sheet = P / 'motor-permit-review.kicad_sch'
    header = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Phase27 motor bounded-permit study") (date "2026-10-24") (rev "UNAPPROVED"))'
    sheet.write_text(header + ' (lib_symbols ' + ''.join(sx.dumps(x) for x in w.libs.values()) + ')\n' + '\n'.join(w.objects) + ' (embedded_fonts no))\n')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text()); project['erc']['erc_exclusions'] = []
    (P / 'motor-permit-review.kicad_pro').write_text(json.dumps(project, indent=2) + '\n')
    commands = []
    prior = V / 'commands.json'
    if prior.exists() and any(x['returncode'] for x in json.loads(prior.read_text())):
        saved = V / 'failed-runs' / sha(prior)[:12]
        saved.mkdir(parents=True, exist_ok=True)
        for old in [prior, *V.glob('*.log')]:
            target = saved / old.name
            if not target.exists():
                target.write_bytes(old.read_bytes())
    def run(name, args):
        result = subprocess.run(list(map(str, args)), cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        (V / (name + '.log')).write_text(result.stdout + result.stderr)
        commands.append({'name': name, 'command': list(map(str, args)), 'returncode': result.returncode})
        dump(V / 'commands.json', commands); assert result.returncode == 0, name
    cli = K / 'kicad-cli.exe'
    run('netlist', [cli, 'sch', 'export', 'netlist', '-o', V / 'review.net', sheet])
    run('ERC', [cli, 'sch', 'erc', '--format', 'json', '-o', V / 'erc.json', sheet])
    run('SVG', [cli, 'sch', 'export', 'svg', '-o', V / 'svg', sheet])
    tree = sx.loads((V / 'review.net').read_text())
    nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1].removeprefix('/')
             for net in one(tree, 'nets')[1:] for n in children(net, 'node')}
    validate_nodes(nodes)
    assert not [v for s in json.loads((V / 'erc.json').read_text())['sheets'] for v in s['violations']]
    run('logic-tests', [sys.executable, Path(__file__).with_name('phase27_motor_permit_test.py')])
    dump(V / 'timing.json', timing())
    with (P / 'pin-net-review.csv').open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['reference', 'pin', 'exported_net'])
        writer.writerows((r, pin, net) for (r, pin), net in sorted(nodes.items()) if not r.startswith(('#', 'X')))
    with (P / 'bom-review.csv').open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['reference', 'candidate', 'footprint', 'status'])
        for r, (mpn, _) in PARTS.items():
            writer.writerow([r, mpn, '', 'UNAPPROVED; LAND/HEIGHT/PRICE/SOURCING PENDING'])
        for r, val, _, _ in passives:
            writer.writerow([r, val, '', 'UNSELECTED MPN/LAND; TCR/DERATING PENDING'])
    assert all(sha(ROOT / path) == digest for path, digest in protected.items())
    source_files = [Path(__file__), Path(__file__).with_name('phase27_motor_permit_test.py'),
                    sheet, P / 'motor-permit-review.kicad_sym', P / 'sym-lib-table',
                    P / 'README.md', P / 'pin-net-review.csv', P / 'bom-review.csv', V / 'sources.json']
    dump(V / 'audit.json', {'status': 'ISOLATED LOGIC STUDY PASS; HARDWARE SAFETY QUALIFICATION OPEN',
         'ERC_errors': 0, 'ERC_warnings': 0, 'IC_pin_net_checks': 30,
         'model_tests': 13, 'wiring_mutations_rejected': 8,
         'known_counterexample': 'Open RSET/ISET below about500nA can leave timer pulse HIGH indefinitely. Not acceptable as a sole fault-tolerant maximum-on protection.',
         'model_scope': 'Ideal discrete-event logic, not analog simulation, gate-delay proof or hardware testing',
         'production_unchanged': True, 'protected_files': len(protected),
         'PCB_sha256': sha(ROOT / 'hardware/popcalc.kicad_pcb'), 'charging_enabled': False,
         'physical_tested': False, 'GPIO_assignments_changed': False,
         'review_source_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in source_files}})
    import pymupdf
    doc = pymupdf.open(next((V / 'svg').glob('*.svg')))
    doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(str(V / 'review-render.png')); doc.close()
    print('PASS: isolated ERC0/0;30 connected IC terminals;13 ideal model tests/8 rejected wiring mutations; RSET-open safety counterexample recorded; production unchanged')


if __name__ == '__main__':
    main()
