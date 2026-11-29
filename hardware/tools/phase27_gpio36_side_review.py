"""Build an isolated GPIO36 side-button electrical review; never edits production."""
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 'hardware/rev1/proposals/phase27-side-button'
E = Path('D:/popcalc-offload/phase27-side-button')
K = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def main():
    sys.path.insert(0, str(ROOT / 'hardware/tools'))
    from kicad_native import Sheet

    P.mkdir(parents=True, exist_ok=True)
    E.mkdir(parents=True, exist_ok=True)
    w = Sheet('phase27-side-button-review',
              'GPIO36 SIDE-BUTTON ELECTRICAL REVIEW - FOOTPRINT NOT RELEASED', 1)
    w.component('Device:R', 'R9501', '10k 1% PULL-UP / ROUTINE PASSIVE',
                63.5, 68.58,
                {'1': 'VDD_IO_4_3V3_REVIEW', '2': 'POWER_REQUEST_N'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-0710KL', refpos=(45.72, 48.26))
    w.component('power:PWR_FLAG', '#FLG0951', 'MODULE 3V3 REVIEW BOUNDARY',
                63.5, 59.69, {'1': 'VDD_IO_4_3V3_REVIEW'}, footprint='',
                refpos=(45.72, 53.34))
    w.component('Device:C', 'C9501', '100nF 10V X7R / ROUTINE PASSIVE',
                116.84, 68.58,
                {'1': 'POWER_REQUEST_N', '2': 'GND'},
                footprint='Capacitor_SMD:C_0603_1608Metric',
                mpn='CC0603KRX7R7BB104', refpos=(96.52, 48.26))
    w.component('Switch:SW_Push', 'SW9501', 'EVPAT2L1B000 / NO CONTACT',
                172.72, 68.58,
                {'1': 'POWER_REQUEST_N', '2': 'BUTTON_TO_R9502'},
                footprint='', mpn='EVPAT2L1B000', refpos=(149.86, 48.26))
    w.component('Device:R', 'R9502', '1k 1% SERIES / ROUTINE PASSIVE',
                172.72, 116.84,
                {'1': 'BUTTON_TO_R9502', '2': 'GND'},
                footprint='Resistor_SMD:R_0603_1608Metric',
                mpn='RC0603FR-071KL', refpos=(152.4, 95.25))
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
    w.text('RC screen only: Rpull=10k +/-1%, C=100nF nominal gives tau=0.99..1.01ms before capacitor tolerance/bias. At 3ms the nominal step is 94.9..95.2% of rail; VIH(min)=0.75 x VDDIO is reached at about 1.38..1.40ms nominal. This is not reset/strap qualification.',
           25.4, 238.76, 1.2)
    w.text('Pressed divider screen at 3.3V: Rpull 9.9..10.1k and Rseries 0.99..1.01k give POWER_REQUEST_N about 0.295..0.306V; ideal contact current about 0.297..0.303mA. Confirm switch load condition and actual rail.',
           25.4, 262.89, 1.2)
    w.text('MECHANICAL BLOCKER: EVPAT page 3 shows reference lands, but not explicit numbered land dimensions/mapping. Keep SW footprint blank; preserve the PCB edge. Do not turn this study into Edge.Cuts.',
           25.4, 277.0, 1.2)

    schematic = P / 'gpio36-side-button-review.kicad_sch'
    header = (f'(kicad_sch (version 20250114) (generator "eeschema") '
              f'(uuid "{w.id}") (paper "A3") '
              '(title_block (title "GPIO36 side button review") '
              '(date "2026-10-26") (rev "DRAFT") '
              '(comment 1 "NOT FOR FABRICATION - footprint and mechanical notch unresolved"))')
    libblock = '(lib_symbols ' + ''.join(__import__('sexpdata').dumps(x) for x in w.libs.values()) + ')'
    schematic.write_text(header + ' ' + libblock + '\n' + '\n'.join(w.objects) +
                         ' (embedded_fonts no))\n', encoding='utf8')
    project = json.loads((ROOT / 'hardware/popcalc.kicad_pro').read_text(encoding='utf8'))
    project['erc']['erc_exclusions'] = []
    review_project = P / 'gpio36-side-button-review.kicad_pro'
    (P / 'gpio36-side-button-review.kicad_pro').write_text(json.dumps(project, indent=2), encoding='utf8')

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
    run('svg', ['sch', 'export', 'svg', '-o', E / 'svg', schematic], E / 'svg')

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
    assert expanded_counts['errors'] == 0, expanded_violations

    # The native netlist is the source of truth for routine passive attributes
    # and the symbol-level pin-to-net map. The switch intentionally has no land.
    components = {str(one(c, 'ref')[1]): c for c in children(one(tree, 'components'), 'comp')}
    expected = {
        'R9501': ('RC0603FR-0710KL', 'Resistor_SMD:R_0603_1608Metric'),
        'R9502': ('RC0603FR-071KL', 'Resistor_SMD:R_0603_1608Metric'),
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
    assert switch_fp == ''

    tau = (9900 * 100e-9, 10100 * 100e-9)
    t_vih = tuple(t * math.log(4) for t in tau)
    pressed = (3.3 * 990 / (10100 + 990), 3.3 * 1010 / (9900 + 1010))
    current = (3.3 / (10100 + 1010), 3.3 / (9900 + 990))
    result = {
        'status': 'ISOLATED NATIVE SCHEMATIC PASS; SWITCH FOOTPRINT AND MECHANICAL EDGE DETAIL BLOCKED; NOT APPROVED',
        'ERC_default': default_counts,
        'ERC_expanded': expanded_counts,
        'ERC_expanded_violations': expanded_violations,
        'pad_map': {'R9501.1': 'VDD_IO_4_3V3_REVIEW',
                    'R9501.2=C9501.1=SW9501.1': 'POWER_REQUEST_N -> U1 pad63/GPIO36',
                    'C9501.2=R9502.2': 'GND',
                    'SW9501.2=R9502.1': 'BUTTON_TO_R9502'},
        'passives': passive_pad_loads,
        'erc_expanded_project': str(strict_project_path),
        'reset_screen': {'tau_ms_nominal_min_max': [t * 1e3 for t in tau],
                         'time_to_VIH_min_nominal_ms': [t * 1e3 for t in t_vih],
                         'fraction_at_3ms_nominal_min_max':
                             [1-math.exp(-.003/t) for t in reversed(tau)],
                         'download_button_condition': 'button released before CHIP_PU rises and throughout the 3ms tH interval; GPIO35 LOW requires GPIO36 HIGH'},
        'pressed_screen': {'node_voltage_V_min_max': list(pressed),
                           'contact_current_A_min_max': list(current),
                           'assumptions': '3.3V rail; ideal 1% resistors; no input leakage'},
        'physical_switch_pin_numbers': {'pin1': 'NO contact to POWER_REQUEST_N',
                                        'pin2': 'NO contact return to R9502 then GND',
                                        'source': 'Panasonic EVPAT PDF page 3 circuit diagram'},
        'footprint_status': 'unassigned intentionally; drawing has reference land pattern but no unambiguous individual copper extents/numbered pad mapping for exact footprint',
        'switch_footprint_erc': 'SW9501 footprint is asserted blank in the exported native netlist. KiCad Switch:SW_Push has no ki_fp_filters property, so native ERC does not emit a missing-footprint warning for this blank field; no warning was fabricated or suppressed.',
        'board_outline_modified': False, 'production_modified': False,
        'schematic_sha256': hashlib.sha256(schematic.read_bytes()).hexdigest(),
    }
    (E / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
