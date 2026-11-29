"""Build/check an isolated, unapproved motor-logic proposal; never save a PCB.

Correct direction straps, condition slow fault/OE edges, bias undriven inputs,
and exercise the exported netlist against the TI direction truth table.
This is not an independent motor safety interlock or production adoption.
"""
from pathlib import Path
import copy
import csv
import hashlib
import itertools
import json
import math
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-motor-logic'
V = P / 'evidence'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin'
LIB = 'MotorLogicReview'
TRANS = 'SN74AVC4T774_PW'
GATE = 'SN74LVC1G17_DBV'
LAND_T = 'TI_PW0016A_REVIEW'
LAND_G = 'TI_DBV0005A_REVIEW'
A = 'IO_1V8_REVIEW'
B = 'LOGIC_3V3_REVIEW'
NETS = {'1': A, '2': A, '3': 'HOST_STEP', '4': 'HOST_DIR',
        '5': 'HOST_STBY_REQUEST', '6': 'HOST_FAULT_N', '7': A,
        '8': 'GND', '9': 'OE_FAST_N', '10': 'GND', '11': 'FAULT_FAST_N',
        '12': 'DRIVER_STBY_REQUEST', '13': 'DRIVER_DIR', '14': 'DRIVER_STEP',
        '15': B, '16': A}
NAMES = {'1': 'DIR1', '2': 'DIR2', '3': 'A1', '4': 'A2', '5': 'A3',
         '6': 'A4', '7': 'DIR3', '8': 'DIR4', '9': '~{OE}', '10': 'GND',
         '11': 'B4', '12': 'B3', '13': 'B2', '14': 'B1', '15': 'VCCB', '16': 'VCCA'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def validate_nodes(nodes):
    """Contract over actual exported nets, including safe idle polarity/bias."""
    assert all(nodes['U901', n] == net for n, net in NETS.items())
    for ref, rail, incoming, outgoing in [('U902', B, 'FAULT_RAW_OD_N', 'FAULT_FAST_N'),
                                          ('U903', A, 'HOST_TRANSLATE_OE_N', 'OE_FAST_N')]:
        assert nodes[ref, '2'] == incoming and nodes[ref, '4'] == outgoing
        assert nodes[ref, '3'] == 'GND' and nodes[ref, '5'] == rail
    pulls = {'R901': ('HOST_STEP', 'GND'), 'R902': ('HOST_DIR', 'GND'),
             'R903': ('HOST_STBY_REQUEST', 'GND'), 'R904': ('HOST_FAULT_N', 'GND'),
             'R905': ('DRIVER_STEP', 'GND'), 'R906': ('DRIVER_DIR', 'GND'),
             'R907': ('DRIVER_STBY_REQUEST', 'GND'),
             'R908': ('HOST_TRANSLATE_OE_N', A), 'R909': ('OE_FAST_N', A),
             'R910': (B, 'FAULT_RAW_OD_N'), 'R911': ('SIDE_REQUEST_N', A)}
    for ref, pair in pulls.items():
        assert (nodes[ref, '1'], nodes[ref, '2']) == pair, ref
    for ref, rail in [('C901', A), ('C902', B), ('C903', B), ('C904', A), ('C905', 'FAULT_RAW_OD_N')]:
        assert nodes[ref, '1'] == rail and nodes[ref, '2'] == 'GND', ref
    assert nodes['SW901', '1'] == 'SIDE_REQUEST_N' and nodes['SW901', '2'] == 'GND'


def pad_geometry(which):
    if which == LAND_T:
        return {str(i): (round(-2.9 if i <= 8 else 2.9, 4),
                         round(-2.275 + (i - 1) * .65 if i <= 8 else 2.275 - (i - 9) * .65, 4),
                         1.5, .45) for i in range(1, 17)}
    return {str(i): (x, y, 1.1, .6) for i, x, y in
            [(1, -1.3, -.95), (2, -1.3, 0), (3, -1.3, .95), (4, 1.3, .95), (5, 1.3, -.95)]}


def native():
    import pcbnew as pcb
    rows = {}
    for name in (LAND_T, LAND_G):
        fp = pcb.FootprintLoad(str(P / 'MotorLogicReview.pretty'), name)
        assert fp
        actual = {p.GetNumber(): [pcb.ToMM(p.GetPosition().x), pcb.ToMM(p.GetPosition().y),
                                  pcb.ToMM(p.GetSize().x), pcb.ToMM(p.GetSize().y)] for p in fp.Pads()}
        expected = pad_geometry(name)
        assert set(actual) == set(expected)
        for n, values in actual.items():
            assert all(abs(x - y) < .000001 for x, y in zip(values, expected[n])), (n, values)
        rows[name] = actual
    dump(V / 'native-land.json', {'status': 'NUMBERED COPPER GEOMETRY PASS; NOT DFM RELEASE',
         'drawings': ['TI PW0016A 4220204/B 12/2023 physical p41',
                      'TI DBV0005A 4214839/K 08/2024 physical p24'],
         'pads_mm': rows, 'PCB_created_or_saved': False,
         'courtyard': 'provisional assembly reserve, not a manufacturer tolerance qualification'})


def make_land(name, body, drawing):
    folder = P / 'MotorLogicReview.pretty'
    folder.mkdir(exist_ok=True)
    pads = pad_geometry(name)
    width, height = body
    # Native footprint file only; no board or layout is instantiated.
    text = f'''(footprint "{name}" (version 20241229) (generator "popcalc_review")
      (layer "F.Cu") (descr "UNAPPROVED REVIEW: {drawing}; exact example copper; provisional courtyard")
      (attr smd)
      (property "Reference" "REF**" (at 0 {-height/2-1.5} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
      (property "Value" "{name}" (at 0 {height/2+1.5} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))
      (fp_rect (start {-width/2} {-height/2}) (end {width/2} {height/2}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
      (fp_circle (center {-width/2+.25} {-height/2+.3}) (end {-width/2+.35} {-height/2+.3}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
    '''
    for n, (x, y, w, h) in pads.items():
        text += f'(pad "{n}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio {round(.05/min(w,h),8)}))\n'
    ex = max(abs(x) + w / 2 for x, y, w, h in pads.values()) + .25
    ey = max(height / 2, max(abs(y) + h / 2 for x, y, w, h in pads.values())) + .25
    text += f'(fp_rect (start {-ex} {-ey}) (end {ex} {ey}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd")))\n'
    (folder / (name + '.kicad_mod')).write_text(text, encoding='utf8')


def main():
    from kicad_native import Sheet, cache, sx, tag, one, children
    V.mkdir(parents=True, exist_ok=True)
    protected = json.loads((ROOT / 'hardware/validation/phase27-current/source-after.json').read_text())
    assert all(sha(ROOT / p) == d for p, d in protected.items())
    make_land(LAND_T, (4.4, 5), 'TI PW0016A 4220204/B')
    make_land(LAND_G, (1.6, 2.9), 'TI DBV0005A 4214839/K')
    symbols = {}
    translator_pins = [(str(i), NAMES[str(i)], 'power_in' if i in (10, 15, 16) else
                       'bidirectional' if i in (3, 4, 5, 6, 11, 12, 13, 14) else 'input',
                       -15.24 if i <= 8 else 15.24,
                       17.78 - (i - 1) * 5.08 if i <= 8 else -17.78 + (i - 9) * 5.08,
                       0 if i <= 8 else 180) for i in range(1, 17)]
    gate_pins = [('1', 'NC', 'no_connect', -5.08, 10.16, 270),
                 ('2', 'A', 'input', -10.16, 0, 0), ('3', 'GND', 'power_in', 0, -10.16, 90),
                 ('4', 'Y', 'output', 10.16, 0, 180), ('5', 'VCC', 'power_in', 0, 15.24, 270)]
    for name, pins, land, hw in [(TRANS, translator_pins, LAND_T, (10.16, 21.59)),
                                (GATE, gate_pins, LAND_G, (5.08, 5.08))]:
        pin_text = ''.join(f'(pin {kind} line (at {x} {y} {angle}) (length 5.08) (name "{label}" (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))'
                           for n, label, kind, x, y, angle in pins)
        url = 'sn74avc4t774' if name == TRANS else 'sn74lvc1g17'
        item = sx.loads(f'''(symbol "{LIB}:{name}" (pin_names (offset .5)) (in_bom yes) (on_board yes)
          (property "Reference" "U" (at 0 {hw[1]+5.08} 0) (effects (font (size 1 1))))
          (property "Value" "{name}" (at 0 {hw[1]+2.54} 0) (effects (font (size 1 1))))
          (property "Footprint" "{LIB}:{land}" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
          (property "Datasheet" "https://www.ti.com/lit/ds/symlink/{url}.pdf" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
          (symbol "{name}_0_1" (rectangle (start {-hw[0]} {hw[1]}) (end {hw[0]} {-hw[1]}) (stroke (width 0) (type default)) (fill (type background))))
          (symbol "{name}_1_1" {pin_text}))''')
        cache[LIB + ':' + name] = item
        local = copy.deepcopy(item); local[1] = name; symbols[name] = local
    (P / 'motor-logic-review.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "popcalc_review") ' + ''.join(sx.dumps(x) for x in symbols.values()) + ')\n')
    (P / 'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "MotorLogicReview") (type "KiCad") (uri "${KIPRJMOD}/motor-logic-review.kicad_sym") (options "") (descr "Unapproved isolated motor logic")))\n')
    (P / 'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MotorLogicReview") (type "KiCad") (uri "${KIPRJMOD}/MotorLogicReview.pretty") (options "") (descr "TI example copper, review only")))\n')
    w = Sheet('phase27-motor-logic-review', 'UNAPPROVED MOTOR LOGIC - NO MOTOR PERMIT IMPLEMENTED', 1)
    w.component(LIB + ':' + TRANS, 'U901', 'SN74AVC4T774PWR CANDIDATE', 139.7, 76.2, NETS,
                mpn='SN74AVC4T774PWR', refpos=(111.76, 40.64))
    gate_maps = {'U902': {'1': None, '2': 'FAULT_RAW_OD_N', '3': 'GND', '4': 'FAULT_FAST_N', '5': B},
                 'U903': {'1': None, '2': 'HOST_TRANSLATE_OE_N', '3': 'GND', '4': 'OE_FAST_N', '5': A}}
    for ref, x, y in [('U902', 279.4, 76.2), ('U903', 279.4, 124.46)]:
        w.component(LIB + ':' + GATE, ref, 'SN74LVC1G17DBVR CANDIDATE', x, y, gate_maps[ref],
                    mpn='SN74LVC1G17DBVR', refpos=(250.19, y - 24.13))
    host = ['HOST_STEP', 'HOST_DIR', 'HOST_STBY_REQUEST', 'HOST_FAULT_N', 'HOST_TRANSLATE_OE_N', 'SIDE_REQUEST_N', 'GND']
    driver = ['DRIVER_STEP', 'DRIVER_DIR', 'DRIVER_STBY_REQUEST', 'FAULT_RAW_OD_N', 'GND']
    for ref, x, y, nets in [('X901', 48.26, 63.5, host), ('X902', 373.38, 63.5, driver),
                            ('X903', 373.38, 124.46, [A, B, 'GND'])]:
        w.component('Connector_Generic:Conn_01x' + str(len(nets)).zfill(2), ref, 'NONPHYSICAL BOUNDARY', x, y,
                    {str(i + 1): net for i, net in enumerate(nets)}, footprint='', refpos=(x - 22.86, y - 13.97))
    for i, obj in enumerate(w.objects):
        if any('(reference "' + ref + '"' in obj for ref in ('X901', 'X902', 'X903')):
            w.objects[i] = obj.replace('(in_bom yes)', '(in_bom no)').replace('(on_board yes)', '(on_board no)')
    resistors = [('R901', '47k STUDY', 'HOST_STEP', 'GND'), ('R902', '47k STUDY', 'HOST_DIR', 'GND'),
                 ('R903', '47k STUDY', 'HOST_STBY_REQUEST', 'GND'), ('R904', '100k STUDY', 'HOST_FAULT_N', 'GND'),
                 ('R905', '100k STUDY', 'DRIVER_STEP', 'GND'), ('R906', '100k STUDY', 'DRIVER_DIR', 'GND'),
                 ('R907', '100k STUDY', 'DRIVER_STBY_REQUEST', 'GND'),
                 ('R908', '47k STUDY', 'HOST_TRANSLATE_OE_N', A), ('R909', '47k STUDY', 'OE_FAST_N', A),
                 ('R910', '18k EXISTING DRIVER RC STUDY', B, 'FAULT_RAW_OD_N'),
                 ('R911', '47k STUDY', 'SIDE_REQUEST_N', A)]
    capacitors = [('C901', '100nF STUDY', A, 'GND'), ('C902', '100nF STUDY', B, 'GND'),
                  ('C903', '100nF STUDY', B, 'GND'), ('C904', '100nF STUDY', A, 'GND'),
                  ('C905', '10nF EXISTING DRIVER RC STUDY', 'FAULT_RAW_OD_N', 'GND')]
    for index, (ref, value, n1, n2) in enumerate(resistors + capacitors):
        x, y = 38.1 + (index % 8) * 48.26, 182.88 + (index // 8) * 38.1
        w.component('Device:R' if ref[0] == 'R' else 'Device:C', ref, value, x, y,
                    {'1': n1, '2': n2}, footprint='', refpos=(x - 17.78, y - 13.97))
    w.component('Switch:SW_Push', 'SW901', 'NO SIDE CONTACT / MPN PENDING', 350.52, 147.32,
                {'1': 'SIDE_REQUEST_N', '2': 'GND'}, footprint='', refpos=(325.12, 134.62))
    for i, net in enumerate(('GND', A, B)):
        w.component('power:PWR_FLAG', '#FLG90' + str(i), 'PWR_FLAG', 38.1 + i * 50.8, 246.38, {'1': net}, footprint='')
    w.text('REVIEW ONLY: no GPIO assignment, motor supply, endpoint interlock or safe drive permit is implemented.\nDIR1/2/3 HIGH = A to B. DIR4 LOW = B to A. OE HIGH = all outputs disabled.\nU902 conditions the slow open-drain fault RC; it NEVER drives the RAW EN/FAULT node.\nU903 conditions OE release; default disable request HIGH. Output edges/loading still require measurement.\nSide NO contact pulls LOW; its resistor pulls UP to the actual host domain, not to ground.', 20.32, 260.35, 1.1)
    w.text('All resistor/capacitor/switch MPNs and footprints intentionally UNSELECTED. No part is approved for production.\nU901 is AVC/PW, not AXC/RSV: their power-sequence claims and package numbering are not interchangeable.\nSTBY here is a REQUEST only: a separately approved hardware latch/bounded motor permit must inhibit motion.\nBench validation of ramp/reset/partial-power, IO loading, thresholds and maximum edge times remains PENDING.', 20.32, 274.32, 1.1)
    sheet = P / 'motor-logic-review.kicad_sch'
    header = f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{w.id}") (paper "A3") (title_block (title "Phase27 isolated motor-logic correction") (date "2026-10-24") (rev "UNAPPROVED"))'
    sheet.write_text(header + ' (lib_symbols ' + ''.join(sx.dumps(x) for x in w.libs.values()) + ')\n' + '\n'.join(w.objects) + ' (embedded_fonts no))\n')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text()); project['erc']['erc_exclusions'] = []
    (P / 'motor-logic-review.kicad_pro').write_text(json.dumps(project, indent=2) + '\n')
    commands = []
    def run(name, args):
        result = subprocess.run(list(map(str, args)), cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
        (V / (name + '.log')).write_text(result.stdout + result.stderr)
        commands.append({'name': name, 'command': list(map(str, args)), 'returncode': result.returncode})
        dump(V / 'commands.json', commands)
        assert result.returncode == 0, name
    cli = K / 'kicad-cli.exe'
    run('netlist', [cli, 'sch', 'export', 'netlist', '-o', V / 'review.net', sheet])
    run('ERC', [cli, 'sch', 'erc', '--format', 'json', '-o', V / 'erc.json', sheet])
    run('SVG', [cli, 'sch', 'export', 'svg', '-o', V / 'svg', sheet])
    run('native-land', [K / 'python.exe', Path(__file__), '--native'])
    tree = sx.loads((V / 'review.net').read_text())
    nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1].removeprefix('/')
             for net in one(tree, 'nets')[1:] for n in children(net, 'node')}
    validate_nodes(nodes)
    assert all(nodes['U901', n] == net for n, net in NETS.items())
    for ref, mapping in gate_maps.items():
        assert all(nodes[ref, n] == net for n, net in mapping.items() if net is not None)
    assert nodes['U902', '4'] == nodes['U901', '11'] != nodes['U902', '2']
    assert nodes['U903', '4'] == nodes['U901', '9'] != nodes['U903', '2']
    assert nodes['R911', '2'] == A and nodes['SW901', '2'] == 'GND'
    erc = json.loads((V / 'erc.json').read_text())
    violations = [v for s in erc['sheets'] for v in s['violations']]
    assert not violations, violations
    # Truth table is independently taken from SCES693I Table7-1.
    # Evaluate actual exported direction straps, not a hard-coded desired map.
    cases = []
    for pa, pb, disable, step, direction, stby, fault in itertools.product((0, 1), repeat=7):
        enabled = bool(pa and pb and not disable)
        observed = []
        for index, input_bit in enumerate((step, direction, stby, fault)):
            pin = ('1', '2', '7', '8')[index]
            dir_high = nodes['U901', pin] == A
            route = ('A_TO_B' if dir_high else 'B_TO_A') if enabled else 'HI_Z'
            assert route == (('A_TO_B' if index < 3 else 'B_TO_A') if enabled else 'HI_Z')
            observed.append({'direction': route, 'output': input_bit if enabled else 0})
        cases.append({'rails_valid_A_B': [pa, pb], 'disable': disable, 'inputs': [step, direction, stby, fault], 'outputs': observed})
    dump(V / 'logic-cases.json', {'model': 'Ideal static truth-table/netlist check only; rail=0 models GND, not an arbitrary brownout voltage',
         'cases': cases, 'analog_simulation': False, 'physical_tested': False})
    run('contract-fault-injection', [sys.executable, Path(__file__).with_name('phase27_motor_logic_review_test.py')])
    tau = 18000 * 10e-9
    rise = tau * math.log(.7 / .3)
    slow_ns_per_V = rise / (3.3 * .4) * 1e9
    assert slow_ns_per_V > 5 * 1000
    with (P / 'pin-net-review.csv').open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['reference', 'pin', 'exported_net'])
        writer.writerows((r, n, net) for (r, n), net in sorted(nodes.items()) if not r.startswith(('#', 'X')))
    with (P / 'bom-review.csv').open('w', newline='') as f:
        writer = csv.writer(f); writer.writerow(['reference', 'candidate', 'footprint', 'status'])
        for r, mpn, land in [('U901', 'SN74AVC4T774PWR', LAND_T), ('U902', 'SN74LVC1G17DBVR', LAND_G), ('U903', 'SN74LVC1G17DBVR', LAND_G)]:
            writer.writerow([r, mpn, LIB + ':' + land, 'UNAPPROVED ISOLATED CANDIDATE'])
        for r, value, _, _ in resistors + capacitors:
            writer.writerow([r, value, '', 'MPN/LAND/DERATING UNSELECTED'])
        writer.writerow(['SW901', 'NO side contact study', '', 'MPN/LAND/ACTUATOR PENDING'])
    assert all(sha(ROOT / p) == d for p, d in protected.items())
    files = [Path(__file__), sheet, P / 'motor-logic-review.kicad_sym', P / 'sym-lib-table', P / 'fp-lib-table',
             P / 'pin-net-review.csv', P / 'bom-review.csv', P / 'README.md', V / 'sources.json',
             Path(__file__).with_name('phase27_motor_logic_review_test.py'),
             *sorted((P / 'MotorLogicReview.pretty').glob('*.kicad_mod'))]
    dump(V / 'audit.json', {'status': 'ISOLATED REVIEW PASS; PRODUCTION INTEGRATION BLOCKED',
         'ERC_errors': 0, 'ERC_warnings': 0, 'translator_pin_net_checks': 16,
         'static_netlist_truth_cases': len(cases), 'raw_fault_RC_tau_us': tau * 1e6,
         'fault_injection': {'unittest_methods': 2, 'rejected_wiring_mutations': 12},
         'raw_fault_RC_30_70_rise_us': rise * 1e6, 'raw_fault_RC_30_70_average_ns_per_V': slow_ns_per_V,
         'AVC_recommended_max_input_ns_per_V': 5, 'raw_RC_direct_connection': 'REJECTED; nominal analytical screening',
         'Schmitt_conditioners': 'UNAPPROVED CANDIDATES; not measured edge compliance or an independent safety latch',
         'GPIO_assignments_changed': False, 'protected_files': len(protected), 'production_unchanged': True,
         'PCB_sha256': sha(ROOT / 'hardware/popcalc.kicad_pcb'), 'charging_enabled': False, 'physical_tested': False,
         'review_source_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}})
    import pymupdf
    doc = pymupdf.open(next((V / 'svg').glob('*.svg')))
    doc[0].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(str(V / 'review-render.png')); doc.close()
    print('PASS: ERC0/0;16 translator pins;128 static truth cases;2 native TI example lands;23 protected files unchanged')


if __name__ == '__main__':
    native() if '--native' in sys.argv else main()
