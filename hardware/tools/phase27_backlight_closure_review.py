"""Source-bound corner screen for the isolated TPS61165 backlight proposal.

Review-only: does not edit production hardware files or qualify parts.
"""
from decimal import Decimal as D
from pathlib import Path
import hashlib
import json
import csv
import re
import subprocess
import sexpdata

ROOT = Path(__file__).resolve().parents[2]
OUT = Path('D:/popcalc-offload/phase27-backlight-closure-20261026')
PANEL = ROOT / 'hardware/datasheets/hothmi-st7701s.pdf'
NETS = ROOT / 'hardware/rev1/proposals/phase23d/display-pin-net.csv'
SCHEMATIC = ROOT / 'hardware/rev1/proposals/phase23d/display-review.kicad_sch'
KICAD_CLI = Path.home() / 'AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tag(node):
    return str(node[0]) if isinstance(node, list) and node else ''


def _one(node, key):
    return next(child for child in node if _tag(child) == key)


def _native_values(netlist_path):
    tree = sexpdata.loads(netlist_path.read_text(encoding='utf8'))
    components = {str(_one(c, 'ref')[1]): str(_one(c, 'value')[1])
                  for c in _one(tree, 'components')[1:] if _tag(c) == 'comp'}
    def quantity(ref, unit):
        raw = components[ref]
        match = re.match(r'\s*([0-9]+(?:\.[0-9]+)?)\s*' + re.escape(unit) + r'\b', raw, re.I)
        assert match, (ref, raw, unit)
        return D(match.group(1))
    values = {
        'L501': {'raw': components['L501'], 'uH': quantity('L501', 'uH')},
        'C501': {'raw': components['C501'], 'uF': quantity('C501', 'uF')},
        'C502': {'raw': components['C502'], 'uF': quantity('C502', 'uF')},
        'C503': {'raw': components['C503'], 'nF': quantity('C503', 'nF')},
        'R501': {'raw': components['R501'], 'ohm': quantity('R501', 'R')},
        'R502': {'raw': components['R502'], 'kohm': quantity('R502', 'k')},
        'D501': {'raw': components['D501'], 'V': quantity('D501', 'V')},
    }
    tol = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*%', components['R501'])
    assert tol, components['R501']
    values['R501']['tolerance_percent'] = D(tol.group(1))
    for ref in ('C501', 'C502'):
        rating = re.search(r'>=\s*([0-9]+(?:\.[0-9]+)?)\s*V', components[ref], re.I)
        assert rating, (ref, components[ref])
        values[ref]['voltage_rating_V'] = D(rating.group(1))
    return values


def review(netlist_path):
    actual = _native_values(netlist_path)
    with NETS.open(newline='', encoding='utf8') as f:
        connectivity = {(row['reference'], row['pin']): row['net']
                        for row in csv.DictReader(f)}
    expected = {
        ('U501', '1'): '/BL_3V3_REVIEW', ('U501', '2'): '/LCD_BL_PWM_REVIEW',
        ('U501', '3'): '/BL_SW', ('U501', '4'): '/GND',
        ('U501', '5'): '/BL_COMP', ('U501', '6'): '/BL_FB_LED_K',
        ('L501', '1'): '/BL_3V3_REVIEW', ('L501', '2'): '/BL_SW',
        ('D501', '1'): '/BL_LED_A', ('D501', '2'): '/BL_SW',
        ('C501', '1'): '/BL_3V3_REVIEW', ('C501', '2'): '/GND',
        ('C502', '1'): '/BL_LED_A', ('C502', '2'): '/GND',
        ('C503', '1'): '/BL_COMP', ('C503', '2'): '/GND',
        ('R501', '1'): '/BL_FB_LED_K', ('R501', '2'): '/GND',
        ('R502', '1'): '/LCD_BL_PWM_REVIEW', ('R502', '2'): '/GND',
        ('J501', '19'): '/BL_FB_LED_K', ('J501', '20'): '/BL_LED_A',
    }
    assert all(connectivity.get(key) == value for key, value in expected.items())
    # HOTHMI selected drawing: 8N20; LED table gives 12 V / 80 mA typical.
    # TI TPS61165 Rev E: VREF 196..204 mV, VIN 3..18 V, VOVP 37..39 V,
    # switch limit 0.96 A minimum at D=Dmax; start-up limit 0.7 A typical.
    r_nom, r_tol = actual['R501']['ohm'], actual['R501']['tolerance_percent']/D('100')
    vref_min, vref_nom, vref_max = D('.196'), D('.200'), D('.204')
    r_min, r_max = r_nom * (1-r_tol), r_nom * (1+r_tol)
    i_min, i_nom, i_max = vref_min/r_max, vref_nom/r_nom, vref_max/r_min
    p_sense_max = vref_max*vref_max/r_min

    # System planning range is 2.85..4.4 V; this is a screening range, not a
    # guaranteed rail. The TPS61165 recommended minimum is 3.0 V.
    vin_system_min, vin_system_max = D('2.85'), D('4.4')
    vin_gap = D('3.0') - vin_system_min
    # 0.96 W is HOTHMI's nominal 12 V x 80 mA point, not a maximum.
    led_typ_power = D('12')*D('.080')
    ideal_input_at_min = led_typ_power / vin_system_min

    # TI RevE allows 10..22 uH,
    # CIN >=1uF, COUT 1..10uF. COMP value has no simple guaranteed bound.
    l_uH, cin_uF, cout_uF = actual['L501']['uH'], actual['C501']['uF'], actual['C502']['uF']
    network = {
        'L501': {'native_netlist_value': actual['L501']['raw'], 'parsed_uH': str(l_uH),
                 'TI_range_uH': ['10', '22'], 'within_TI_range': D('10') <= l_uH <= D('22'),
                 'exact_MPN': None, 'saturation_minimum': None, 'DCR_maximum': None},
        'C501': {'native_netlist_value': actual['C501']['raw'], 'parsed_uF': str(cin_uF),
                 'nominal_meets_TI_CIN_min_1uF': cin_uF >= D('1'),
                 'parsed_voltage_rating_V': str(actual['C501']['voltage_rating_V']),
                 'effective_minimum_at_DC_bias': None,
                 'exact_MPN': None},
        'C502': {'native_netlist_value': actual['C502']['raw'], 'parsed_uF': str(cout_uF),
                 'nominal_within_TI_COUT_1_to_10uF': D('1') <= cout_uF <= D('10'),
                 'parsed_voltage_rating_V': str(actual['C502']['voltage_rating_V']),
                 'effective_minimum_at_DC_bias': None,
                 'exact_MPN': None},
        'C503': {'native_netlist_value': actual['C503']['raw'],
                 'parsed_nF': str(actual['C503']['nF']), 'exact_MPN': None,
                 'loop_stability_qualified': False},
        'D501': {'native_netlist_value': actual['D501']['raw'],
                 'parsed_voltage_class_V': str(actual['D501']['V']), 'exact_MPN': None,
                 'headroom_above_TI_OVP_max_39V_V': str(actual['D501']['V'] - D('39')),
                 'transient_margin_established': False,
                 'surge_current_and_thermal_qualified': False},
        'R501': {'native_netlist_value': actual['R501']['raw'], 'parsed_ohm': str(r_nom),
                 'exact_MPN': None,
                 'current_set_A_min_nom_max': [str(i_min), str(i_nom), str(i_max)],
                 'maximum_sense_power_W': str(p_sense_max),
                 '0.1W_class_sufficient_for_sense_dissipation_only': p_sense_max < D('.1')},
        'R502': {'native_netlist_value': actual['R502']['raw'],
                 'parsed_kohm': str(actual['R502']['kohm']), 'exact_MPN': None},
    }

    assert i_min < i_nom < i_max
    assert i_max < D('.080')  # still cannot infer panel safety: 80mA is typical
    assert p_sense_max < D('.1')
    assert vin_gap == D('.15')
    assert network['L501']['within_TI_range']
    assert network['C501']['nominal_meets_TI_CIN_min_1uF']
    assert network['C502']['nominal_within_TI_COUT_1_to_10uF']
    result = {
        'status': 'BLOCKED FOR COMPONENT APPROVAL; REVIEW CALCULATIONS PASS',
        'selected_panel': 'HOTHMI TFT-H035B22WVIST8N20 V3-0, no-touch',
        'source_bindings': {'schematic': str(SCHEMATIC.relative_to(ROOT)).replace('\\', '/'),
                            'schematic_sha256': sha(SCHEMATIC),
                            'fresh_native_netlist_sha256': sha(netlist_path),
                            'native_netlist_component_values_checked': sorted(actual)},
        'panel_LED_reference': {'voltage_V': '12 typical', 'current_A': '0.080 typical',
                                'maximum_current': None,
                                'source': 'HOTHMI TFT-H035B22 Series Rev0-1, selected drawing physical page 5 and LED table physical page 15',
                                'sha256': sha(PANEL)},
        'TPS61165': {'datasheet': 'TI SLVS790E Rev E',
                     'VIN_recommended_V': ['3', '18'], 'system_screen_V': ['2.85', '4.4'],
                     'minimum_input_gap_V': str(vin_gap),
                     'VREF_V_min_nom_max': ['0.196', '0.200', '0.204'],
                     'switch_limit_A_min_typ_max': ['0.96', '1.2', '1.44'],
                     'startup_switch_limit_A_typical': '0.7',
                     'open_LED_protection_V_min_typ_max': ['37', '38', '39'],
                     'CTRL_low_shutdown_delay_ms_max': '2.5',
                     'shutdown_current_uA': '1 typical at VIN=4.2V',
                     'VIN_pin_absolute_max_V': '20', 'SW_pin_absolute_max_V': '40'},
        'current_set': {'R': actual['R501']['raw'],
                        'LED_current_A_min_nom_max': [str(i_min), str(i_nom), str(i_max)],
                        'sense_resistor_max_power_W': str(p_sense_max),
                        'panel_current_margin': None,
                        'interpretation': 'Numerically below panel 80mA typical point; no safety margin can be established without a panel maximum.'},
        'power_screen': {'at_panel_typical_point_output_W': str(led_typ_power),
                         'ideal_lossless_input_A_at_2.85V': str(ideal_input_at_min),
                         'actual_input_current_bound': None,
                         'reason': 'Efficiency at the exact operating point is typical-curve data; panel maximum load and system minimum rail are not guaranteed.'},
        'passive_network': network,
        'netplan_check': {'source': 'Phase23D exported native netlist CSV',
                          'critical_pin_net_assertions': len(expected),
                          'passed': True,
                          'summary': 'VIN-CIN, VIN-inductor-switch, SW-diode/LED anode, output capacitor, LED cathode-sense return, COMP capacitor, and CTRL pulldown paths match the reviewed topology.'},
        'critical_missing_evidence': [
            'Panel manufacturer maximum LED current, LED string Vf bounds and permitted current/thermal limits for delivered revision.',
            'Guaranteed system VIN minimum at the boost pins during display start-up and peak load; TPS61165 recommended operation starts at 3.0V.',
            'Exact manufacturer MPNs and temperature-corner Isat/Irms/DCR for L501; Bourns SRN5040TA ratings quoted in the existing land review are typical.',
            'Exact diode MPN with VRRM margin above 39V OVP plus switching/transient overshoot, forward-current and thermal evidence.',
            'Exact capacitor MPNs with voltage rating and effective capacitance over DC bias/temperature; 50V output study is only 11V above maximum OVP threshold.',
            'COMP network stability across the selected inductor, diode, capacitors, LED load and panel cable.',
            'Thermal/efficiency/current-limit analysis at low VIN and panel maximum current; the 0.96A limit is a chip limit, not a design target.',
            'Partial-power path: CTRL LOW halts switching after up to 2.5ms but does not isolate VIN-to-output through L/diode; behavior with panel or host rails absent is unqualified.',
            'Panel open/short LED behavior and actual output/OVP transient stress at the connector.'
        ],
        'approval_gate': 'Do not assign/passives or energize panel until panel maximum LED limits and delivered revision are documented, VIN minimum is guaranteed >=3.0V, exact passive ratings/corners and compensation are verified against 39V OVP/transients, and partial-power requirements are explicitly accepted.',
        'charger_enabled': False,
        'production_files_modified': False,
        'physical_tested': False,
    }
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    netlist_path = OUT/'phase23d-fresh-native.net'
    run = subprocess.run([str(KICAD_CLI), 'sch', 'export', 'netlist', '-o', str(netlist_path), str(SCHEMATIC)],
                         cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
    assert run.returncode == 0 and netlist_path.is_file(), run.stdout + run.stderr
    result = review(netlist_path)
    (OUT/'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
