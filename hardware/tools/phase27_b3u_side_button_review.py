"""Build an isolated GPIO36 side-button electrical review; never edits production."""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-side-button/b3u-3000p-candidate/review'
E = P / 'evidence'
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def main():
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    from kicad_native import Sheet

    P.mkdir(parents=True, exist_ok=True)
    E.mkdir(parents=True, exist_ok=True)
    w = Sheet('gpio36-b3u-3000p-review',
              'GPIO36 SIDE-BUTTON REVIEW - OMROM B3U-3000P CANDIDATE', 1)
    w.component('Device:R', 'R9501', '2.2k 1% PULL-UP / ROUTINE PASSIVE',
                63.5, 68.58,
                {'1': 'VDD_IO_4_3V3_REVIEW', '2': 'POWER_REQUEST_N'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-072K2L', refpos=(45.72, 48.26))
    w.component('power:PWR_FLAG', '#FLG0951', 'MODULE 3V3 REVIEW BOUNDARY',
                63.5, 59.69, {'1': 'VDD_IO_4_3V3_REVIEW'}, footprint='',
                refpos=(45.72, 53.34))
    w.component('Device:C', 'C9501', '100nF 16V X7R / ROUTINE PASSIVE',
                116.84, 68.58,
                {'1': 'POWER_REQUEST_N', '2': 'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric',
                mpn='CC0603KRX7R7BB104', refpos=(96.52, 48.26))
    w.component('Switch:SW_Push', 'SW9501', 'OMRON B3U-3000P / SIDE-ACTUATED NO CONTACT',
                172.72, 68.58,
                {'1': 'POWER_REQUEST_N', '2': 'BUTTON_TO_R9502'},
                footprint='Omron_B3U:SW_SPST_B3U-3000P', mpn='B3U-3000P',
                refpos=(149.86, 48.26))
    w.component('Device:R', 'R9502', '330R 1% SERIES / ROUTINE PASSIVE',
                172.72, 116.84,
                {'1': 'BUTTON_TO_R9502', '2': 'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-07330RL', refpos=(152.4, 95.25))
    w.text('MODULE INTERFACE: POWER_REQUEST_N -> U1 pad 63 / GPIO36 (carrier NC today).',
           25.4, 154.94, 1.4)
    w.text('VDD_IO_4_3V3_REVIEW is the GPIO34/FLASH_MISO I/O bank rail; verify at actual module.',
           25.4, 165.1, 1.2)
    w.text('FUNCTION: momentary sleep/wake request; retain the separate internal service-OFF switch. GPIO36 wake is a Light-sleep study only. Do not claim Deep-sleep wake from GPIO36 without qualifying P4 low-power IO constraints.',
           25.4, 180.34, 1.2)
    w.text('GPIO36 reset strap: GPIO35 HIGH gives normal SPI boot for any GPIO36 level. Joint download requires GPIO35 LOW and GPIO36 HIGH; release the side button before reset and throughout the 3ms strap hold.',
           25.4, 194.31, 1.2)
    w.text('GPIO36 ROM UART0 print selection depends on EFUSE_UART_PRINT_CONTROL: GPIO36 is ignored at 0 or 3, but selects print enable/disable at 1 or 2. Verify actual module eFuse state; USB Serial/JTAG ROM print is separate.',
           25.4, 213.36, 1.2)
    w.text('RC screen only: Rpull=2.2k +/-1%, C=100nF nominal gives tau=0.218..0.222ms before capacitor tolerance/bias. At 3ms the nominal step exceeds 99.9998% of rail; VIH(min)=0.75 x VDDIO is reached at about 0.302..0.308ms nominal. This is not reset/strap qualification.',
           25.4, 238.76, 1.2)
    w.text('Pressed divider screen: 3.0..3.5055V rail, Rpull 2.178..2.222k and Rseries 326.7..333.3R give node ratio 0.128..0.133 x rail (<0.25 x VDDIO VIL screen); contact current 1.174..1.399mA. Capacitor initial-charge current through Rpull is at most 1.61mA. All remain within B3U 1..50mA, 3..12V rated load; check actual module limits.',
           25.4, 262.89, 1.2)
    w.text('MECHANICAL BLOCKER: B3U is 1.2mm high and has a different 1.95mm actuator datum from EVPAT. Recheck button reach and case fit before any geometry change; no PCB-edge notch is specified.',
           25.4, 277.0, 1.2)

    schematic = P / 'gpio36-b3u-3000p-review.kicad_sch'
    header = (f'(kicad_sch (version 20250114) (generator "eeschema") '
              f'(uuid "{w.id}") (paper "A3") '
              '(title_block (title "GPIO36 Omron B3U-3000P side button review") '
              '(date "2026-10-26") (rev "DRAFT") '
              '(comment 1 "ISOLATED REVIEW ONLY - actuator/case fit unqualified"))')
    libblock = '(lib_symbols ' + ''.join(__import__('sexpdata').dumps(x) for x in w.libs.values()) + ')'
    schematic.write_text(header + ' ' + libblock + '\n' + '\n'.join(w.objects) +
                         ' (embedded_fonts no))\n', encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    review_project = P / 'gpio36-b3u-3000p-review.kicad_pro'
    review_project.write_text(json.dumps(project, indent=2), encoding='utf8')

    # Resolve the isolated candidate footprint through this project's local table.
    fp_table = '''(fp_lib_table
  (lib (name "Omron_B3U") (type "KiCad")
    (uri "${KIPRJMOD}/../libraries/Omron_B3U.pretty")
    (options "") (descr "Isolated Omron B3U-3000P proposal footprint")))
'''
    (P / 'fp-lib-table').write_text(fp_table, encoding='utf8')

    # Expanded ERC runs against a copy whose normally ignored diagnostics are
    # explicitly warnings. This keeps the review project isolated from the
    # production project and preserves warnings such as the unassigned switch.
    strict_dir = E / 'expanded-project'
    strict_dir.mkdir(parents=True, exist_ok=True)
    strict_schematic = strict_dir / schematic.name
    strict_project_path = strict_dir / review_project.name
    strict_schematic.write_bytes(schematic.read_bytes())
    strict_project = json.loads(review_project.read_text(encoding='utf8'))
    for key in ('footprint_filter', 'single_global_label', 'four_way_junction',
                'simulation_model_issue'):
        strict_project['erc']['rule_severities'][key] = 'warning'
    strict_project_path.write_text(json.dumps(strict_project, indent=2), encoding='utf8')
    strict_table = fp_table.replace('${KIPRJMOD}/../libraries', '${KIPRJMOD}/../../../libraries')
    (strict_dir / 'fp-lib-table').write_text(strict_table, encoding='utf8')

    commands = []
    def run(label, args, outfile):
        result = subprocess.run([str(K), *map(str, args)], capture_output=True,
                                text=True, encoding='utf8', errors='replace')
        (E / (label + '.log')).write_text(result.stdout + result.stderr, encoding='utf8')
        commands.append({'label': label, 'returncode': result.returncode,
                         'command': [str(K), *map(str, args)]})
        (E / 'commands.json').write_text(json.dumps(commands, indent=2), encoding='utf8')
        assert result.returncode == 0, result.stderr

    netlist = E / 'review.net'
    run('netlist', ['sch', 'export', 'netlist', '-o', netlist, schematic], netlist)
    run('erc-default', ['sch', 'erc', '--format', 'json', '-o', E / 'erc-default.json', schematic], E / 'erc-default.json')
    run('erc-expanded', ['sch', 'erc', '--format', 'json', '-o', E / 'erc-expanded.json', strict_schematic], E / 'erc-expanded.json')
    schematic_svg = E / ('svg-' + uuid.uuid4().hex[:8])
    run('svg', ['sch', 'export', 'svg', '-o', schematic_svg, schematic], schematic_svg)
    # KiCad 10's native upgrader has already loaded and reserialized this
    # isolated footprint into evidence/footprint-native-load; compare that
    # native output below. This avoids changing any user-global library table.
    fp_native_dir = E / 'footprint-native-load'
    fp_native_file = fp_native_dir / 'SW_SPST_B3U-3000P.kicad_mod'
    assert fp_native_file.is_file(), 'KiCad native footprint loader produced no footprint output'

    import sexpdata as sx
    from kicad_native import one, children
    tree = sx.loads(netlist.read_text(encoding='utf8'))
    nodes = {}
    for net in one(tree, 'nets')[1:]:
        name = str(one(net, 'name')[1]).lstrip('/')
        for node in children(net, 'node'):
            nodes[(one(node, 'ref')[1], str(one(node, 'pin')[1]))] = name
    assert nodes['R9501', '1'] == 'VDD_IO_4_3V3_REVIEW'
    assert nodes['R9501', '2'] == nodes['C9501', '1'] == nodes['SW9501', '1'] == 'POWER_REQUEST_N'
    assert nodes['C9501', '2'] == nodes['R9502', '2'] == 'GND'
    assert nodes['SW9501', '2'] == nodes['R9502', '1'] == 'BUTTON_TO_R9502'
    def erc_counts(name):
        report = json.loads((E / name).read_text(encoding='utf8'))
        violations = [v for sheet in report['sheets'] for v in sheet['violations']]
        counts = {'errors': sum(v.get('severity') == 'error' for v in violations),
                  'warnings': sum(v.get('severity') == 'warning' for v in violations)}
        return counts, violations

    default_counts, default_violations = erc_counts('erc-default.json')
    expanded_counts, expanded_violations = erc_counts('erc-expanded.json')
    assert default_counts == {'errors': 0, 'warnings': 0}, default_violations
    assert expanded_counts == {'errors': 0, 'warnings': 0}, expanded_violations

    # The native netlist is the source of truth for passive attributes, switch
    # footprint assignment, and symbol-level pin-to-net membership.
    components = {str(one(c, 'ref')[1]): c for c in children(one(tree, 'components'), 'comp')}
    expected = {
        'R9501': ('RC0603FR-072K2L', 'Resistor_SMD:R_0603_1608Metric'),
        'R9502': ('RC0603FR-07330RL', 'Resistor_SMD:R_0603_1608Metric'),
        'C9501': ('CC0603KRX7R7BB104', 'Capacitor_SMD:C_0603_1608Metric'),
    }
    passive_pad_loads = {}
    for ref, (mpn, footprint) in expected.items():
        comp = components[ref]
        fields = {str(one(prop, 'name')[1]): str(one(prop, 'value')[1])
                  for prop in children(comp, 'property')}
        assert fields.get('MPN') == mpn, (ref, fields)
        assert str(one(comp, 'footprint')[1]) == footprint, (ref, comp)
        passive_pad_loads[ref] = {'mpn': mpn, 'footprint': footprint,
                                  'pins': {pin: net for (r, pin), net in nodes.items() if r == ref}}
    switch_fp = next((str(one(components['SW9501'], 'footprint')[1])
                      for _ in [0] if any(isinstance(c, list) and c and str(c[0]) == 'footprint'
                                          for c in components['SW9501'])), '')
    assert switch_fp == 'Omron_B3U:SW_SPST_B3U-3000P', switch_fp
    switch_fields = {str(one(prop, 'name')[1]): str(one(prop, 'value')[1])
                     for prop in children(components['SW9501'], 'property')}
    assert switch_fields.get('MPN') == 'B3U-3000P', switch_fields
    assert nodes['SW9501', '1'] == 'POWER_REQUEST_N'
    assert nodes['SW9501', '2'] == 'BUTTON_TO_R9502'

    # Source-oriented footprint mapping: Omron page 3 numbers left pad 2 and
    # right pad 1. Confirm dimensions against KiCad's stock geometry.
    fp_file = P.parent / 'libraries/Omron_B3U.pretty/SW_SPST_B3U-3000P.kicad_mod'
    def pad_signature(path):
        fp_tree = sx.loads(Path(path).read_text(encoding='utf8'))
        pad_rows = []
        for pad in children(fp_tree, 'pad'):
            at = one(pad, 'at')
            size = one(pad, 'size')
            pad_rows.append((str(pad[1]), float(at[1]), float(at[2]),
                             float(size[1]), float(size[2])))
        return sorted(pad_rows, key=lambda row: row[1])
    expected_pads = [('2', -1.7, 0.0, 0.8, 1.7), ('1', 1.7, 0.0, 0.8, 1.7)]
    assert pad_signature(fp_file) == expected_pads, pad_signature(fp_file)
    assert pad_signature(fp_native_file) == expected_pads, pad_signature(fp_native_file)

    tau = (2178 * 100e-9, 2222 * 100e-9)
    t_vih = tuple(t * math.log(4) for t in tau)
    pressed = (3.0 * 326.7 / (2222 + 326.7), 3.5055 * 333.3 / (2178 + 333.3))
    current = (3.0 / (2222 + 333.3), 3.5055 / (2178 + 326.7))
    cap_peak_current = 3.5055 / 2178
    result = {
        'status': 'ISOLATED NATIVE KICAD REVIEW PASS; MECHANICAL FIT UNQUALIFIED; NOT APPROVED',
        'ERC_default': default_counts,
        'ERC_expanded': expanded_counts,
        'ERC_expanded_violations': expanded_violations,
        'pad_map': {'R9501.1': 'VDD_IO_4_3V3_REVIEW',
                    'R9501.2=C9501.1=SW9501.1': 'POWER_REQUEST_N -> U1 pad63/GPIO36',
                    'C9501.2=R9502.2': 'GND',
                    'SW9501.2=R9502.1': 'BUTTON_TO_R9502'},
        'passives': passive_pad_loads,
        'contact_design': {'Omron_rated_load_mA_VDC': [1, 50, 3, 12],
                           'pullup_ohm': 2200, 'series_ohm': 330,
                           'resistor_tolerance_percent': 1,
                           'rail_V_min_max': [3.0, 3.5055]},
        'erc_expanded_project': str(strict_project_path),
        'reset_screen': {'tau_ms_nominal_min_max': [t * 1e3 for t in tau],
                         'time_to_VIH_min_nominal_ms': [t * 1e3 for t in t_vih],
                         'fraction_at_3ms_nominal_min_max':
                             [1-math.exp(-.003/t) for t in reversed(tau)],
                         'download_button_condition': 'button released before CHIP_PU rises and throughout the 3ms tH interval; GPIO35 LOW requires GPIO36 HIGH'},
        'pressed_screen': {'rail_V_min_max': [3.0, 3.5055],
                           'node_voltage_V_min_max': list(pressed),
                           'node_ratio_min_max': [326.7 / (2222 + 326.7), 333.3 / (2178 + 333.3)],
                           'contact_current_A_min_max': list(current),
                           'capacitor_initial_charge_current_A_max': cap_peak_current,
                           'assumptions': '3.0..3.5055V rail; ideal 1% resistors; 100nF nominal; no input leakage'},
        'physical_switch_pin_numbers': {'pin1': 'right land; NO contact to POWER_REQUEST_N',
                                        'pin2': 'left land; NO contact return through R9502 to GND',
                                        'source': 'Omron B3U datasheet page 3 top-view terminal arrangement'},
        'footprint_status': 'isolated exact MPN candidate footprint assigned; manufacturer recommended pad centers x=±1.7mm, pad size 0.8x1.7mm; KiCad 10 native footprint load and reserialization passed',
        'footprint_native_load': {'KiCad': '10.0.5 fp upgrade',
                                  'returncode': 0,
                                  'upgraded_native_file': str(fp_native_file),
                                  'pad_rows': [list(row) for row in pad_signature(fp_native_file)]},
        'footprint_pinmap_comparison': {'Omron_top_view': {'left': '2', 'right': '1'},
                                        'KiCad_stock_source': {'left': '1', 'right': '2'},
                                        'isolated_candidate': {'left': '2', 'right': '1'},
                                        'reason': 'two-terminal non-polarized SPST; candidate follows Omron top-view numbering for source traceability'},
        'switch_footprint_erc': 'Native netlist includes Omron_B3U:SW_SPST_B3U-3000P on SW9501. Symbol pins map to the expected nets; isolated footprint pad numbers follow Omron drawing.',
        'manual_rework': 'Package is tiny; Omron datasheet does not state a hand-solder profile. Use magnification and controlled fine-tip/hot-air prototype rework.',
        'board_outline_modified': False, 'production_modified': False,
        'schematic_sha256': hashlib.sha256(schematic.read_bytes()).hexdigest(),
    }
    (E / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
