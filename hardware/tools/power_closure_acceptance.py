"""Read-only, current-source power closure screen. Never authorizes charging.

Exports the production netlist itself rather than trusting a historical audit.
Numerical examples are explicitly conditional; missing bounds stay missing.
"""
import argparse
import itertools
import hashlib
import json
import math
from pathlib import Path
import subprocess

from phase27_sch_common import H, ROOT, kids, load, one, settings
from phase27_capacitor_budget import evaluate as capacitor_budget
from phase27_battery_ts import resistance, screen as ntc_screen


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError('Expected a positive finite number')
    return value


def passive_ntc_ratio(cold_r, hot_r, series_r=0, parallel_r=None):
    """Ratio for Rs + (NTC || Rp); nonnegative passives cannot increase it."""
    positive(cold_r)
    positive(hot_r)
    if cold_r < hot_r or not math.isfinite(series_r) or series_r < 0:
        raise ValueError('Invalid ordered NTC resistances/passive value')
    if parallel_r is not None:
        positive(parallel_r)
        cold_r = cold_r * parallel_r / (cold_r + parallel_r)
        hot_r = hot_r * parallel_r / (hot_r + parallel_r)
    return (series_r + cold_r) / (series_r + hot_r)


def decay_time(v_start, v_target, resistance_ohm, capacitance_f, injection_a=0):
    """Ideal constant-injection RC discharge; no Q1/Q3 switching-time credit."""
    for value in [v_start, v_target, resistance_ohm, capacitance_f]:
        positive(value)
    if not math.isfinite(injection_a) or injection_a < 0 or v_start <= v_target:
        raise ValueError('Invalid initial state/injection')
    final = injection_a * resistance_ohm
    if final >= v_target:
        return None
    return resistance_ohm * capacitance_f * math.log((v_start-final)/(v_target-final))


def enable_divider_screen(top, bottom):
    """Static SYS_RAW threshold envelope, including +/-0.2uA EN current.

    Assumes 1% resistors and TI EN min/max thresholds; other leakage,
    transients and battery-to-SYS_RAW drops are deliberately excluded.
    """
    positive(top)
    positive(bottom)
    def envelope(thresholds):
        points = [v * (1 + rtop / rbottom) + current * rtop
                  for v, rtop, rbottom, current in itertools.product(
                      thresholds, (top*.99, top*1.01),
                      (bottom*.99, bottom*1.01), (-.2e-6, .2e-6))]
        return [min(points), max(points)]
    return {'falling_V': envelope((.67, .73)), 'rising_V': envelope((.77, .83))}


def prove_topology(tree):
    comps = {str(one(c, 'ref')[1]): c for c in kids(one(tree, 'components'), 'comp')}
    nodes = {ref: {} for ref in comps}
    nets = {}
    for net in kids(one(tree, 'nets'), 'net'):
        name = str(one(net, 'name')[1])
        nets[name] = set()
        for node in kids(net, 'node'):
            ref, pin = str(one(node, 'ref')[1]), str(one(node, 'pin')[1])
            nodes[ref][pin] = name
            nets[name].add((ref, pin))
    def exact(ref, expected):
        if nodes[ref] != expected:
            raise ValueError(f'Power topology changed at {ref}: {nodes[ref]}')
    exact('JP1', {'1': '/Power/CHG_DISABLE', '2': 'GND'})
    exact('R3', {'1': '/Power/SYS_RAW', '2': '/Power/CHG_DISABLE'})
    exact('R2', {'1': '/Power/CHG_ISET', '2': 'GND'})
    exact('JP3', {'1': '/Power/REG_3V3', '2': '+3V3', '3': '/Power/BENCH_3V3'})
    exact('Q1', {'1': '/Power/MON_GATE', '2': '/Power/PACK_P', '3': '/Power/BAT_MON_IN'})
    exact('Q2', {'1': '+3V3', '2': 'GND', '3': '/Power/MON_GATE'})
    exact('Q3', {'1': '/Power/MON_GATE', '2': 'GND', '3': '/Power/MON_CLAMP'})
    exact('R39', {'1': '/Power/PACK_P', '2': '/Power/MON_GATE'})
    exact('R4', {'1': '/Power/BAT_MON_IN', '2': '/BAT_SENSE'})
    exact('R5', {'1': '/BAT_SENSE', '2': 'GND'})
    exact('R45', {'1': '/BAT_SENSE', '2': '/Power/MON_CLAMP'})
    exact('C6', {'1': '/BAT_SENSE', '2': 'GND'})
    if nets['/Power/PACK_NTC'] != {('J2', '3'), ('U2', '1')}:
        raise ValueError('TS is no longer the reviewed direct external NTC topology')
    if nets['/Power/CHG_DISABLE'] != {('U2', '4'), ('JP1', '1'), ('R3', '2')}:
        raise ValueError('Charge-inhibit network changed')
    values = {ref: str(one(comp, 'value')[1]) for ref, comp in comps.items()}
    expected_values = {'U2': 'BQ24074RGTR', 'U4': 'TPS63070RNMR', 'R2': '1.78k 1%', 'R3': '10k',
                       'R4': '10k 1%', 'R5': '10k 1%', 'R39': '100k',
                       'R45': '100R ADC discharge', 'C6': '100nF',
                       'Q1': 'DMP2035U-7', 'Q2': '2N7002 (Nexperia)', 'Q3': '2N7002 (Nexperia)'}
    for ref, value in expected_values.items():
        if values[ref] != value:
            raise ValueError(f'Power value/part changed: {ref}')
    if 'OPEN' not in values['JP1']:
        raise ValueError('JP1 no longer marked OPEN')
    nominal = {}
    for ref in ['C9', 'C10', 'C11', 'C13', 'C14', 'C15', 'C16', 'C17']:
        rail = '/Power/SYS_RAW' if ref in ['C9', 'C10', 'C11'] else '/Power/REG_3V3'
        exact(ref, {'1': rail, '2': 'GND'})
        nominal[ref] = float(values[ref].split('uF')[0])
    return dict(component_count=len(comps), checked_values=expected_values,
                checked_pins={ref: nodes[ref] for ref in expected_values | {'JP1': '', 'JP3': '', 'J2': ''}},
                direct_TS_members=sorted(nets['/Power/PACK_NTC']),
                raw_supply_members=sorted(nets['/Power/SYS_RAW']),
                raw_supply_inventory_scope='Direct schematic net members only; off-net powered paths and future circuitry are not accounted for.',
                capacitor_nominal_uF=nominal)


def calculations(nominal):
    cold, hot = resistance(0), resistance(45)
    ratio = passive_ntc_ratio(cold, hot)
    required = 2.1 / .3
    rc = [dict(injection_uA=i*1e6, target_V=.3,
               conditional_time_s=decay_time(2.121, .3, 10100, 110e-9, i))
          for i in [0, 1e-6, 10e-6, 30e-6, 100e-6]]
    return {
        'varta_56427201022_charge_current_screen': {
            'battery_candidate_only': True,
            'battery_max_continuous_charge_A': 1.980,
            'bq_iset_factor_max_A_ohm': 975,
            'assumed_R2_min_ohm_1pct': 1780 * .99,
            'programmed_fast_charge_max_A': 975 / (1780 * .99),
            'conditions': 'TI fast-charge test conditions; no external load, input or thermal limiting',
            'limits': 'Current comparison only; voltage tolerance, temperature inhibit, pack fit, transient and physical behaviour remain unqualified.',
            'source': 'https://www.ret.hu/media/product/35666/651749/56427201022.pdf'},
        'regulator_enable_divider_comparison': {
            'current_1M_300k': enable_divider_screen(1e6, 300e3),
            'illustrative_110k_30k': enable_divider_screen(110e3, 30e3),
            'candidate_adopted': False,
            'limits': 'SYS_RAW is not the cell terminal. Switch/PCB leakage, transients, pack voltage and USB interaction are excluded; no discharge safety claim.',
            'source': 'https://www.ti.com/lit/ds/symlink/tps63070.pdf'},
        'charge_inhibit': {
            'static_condition_only': True,
            'R3_upper_ohm_1pct_only': 10100,
            'TI_CE_high_min_V': 1.4,
            'TI_CE_input_current_bound_A': 10e-6,
            'minimum_SYS_RAW_for_static_CE_high_V': 1.4 + 10100*10e-6,
            'claim': 'JP1 open establishes pull-up topology, not startup/fault/thermal qualification',
            'startup_transient_verified': False, 'charging_enabled': False},
        'NTC': {
            'historical_assumed_beta_screen': ntc_screen(),
            'new_passive_window_proof': {
                'assumption': '10k at25C, constant B3380; NOT a qualified pack R/T curve',
                'model_R_at_0C_ohm': cold, 'model_R_at_45C_ohm': hot,
                'maximum_ratio_with_nonnegative_Rs_Rp': ratio,
                'required_nominal_BQ_ratio_2p1_over_p3': required,
                'series_only_Rs_to_match_nominal_both_edges_ohm': (cold-required*hot)/(required-1),
                'simple_series_parallel_correction_possible_under_model': ratio >= required,
                'conclusion': 'No nonnegative Rs+(NTC||Rp) network can match both nominal0C and45C trips for this assumed curve. Actual pack curve/tolerances and a qualified inhibit architecture are required.'}},
        'ADC_poweroff': {
            'existing_R5_is_already_a_passive_discharge_path': True,
            'conditional_R5_only_decay': rc,
            'assumptions': ['Q1 already off; time to achieve OFF excluded',
                            'R5max10.1k andC6max110nF assume25C tolerance only; bias/aging/temperature not established',
                            'constant external injection is a sensitivity input, not measured leakage',
                            '.3V is illustrative, NOT an ESP32-P4 permitted unpowered-pin limit'],
            'Q3_guaranteed_low_VGS_RDSon_available': False,
            'Q1_hot_off_leakage_guaranteed_by_reviewed_table': False,
            'rail_collapse_injection_qualified': False,
            'required_correction': 'Select exact Q2/Q3 with on-resistance specified at the minimum available gate voltage and temperature; validate Q1 hot leakage and rail sequencing. No automatic substitution.'},
        'TPS_capacitance': capacitor_budget(nominal, {}),
        'inductor_sensitivity_correction': {
            'nominal_uH': 1.5, 'initial_tolerance_fraction': .20,
            'example_additional_DC_inductance_drop_fraction': .30,
            'combined_example_minimum_uH': 1.5 * .8 * .7,
            'old_nominal_times_p7_uH': 1.5 * .7,
            'scope': 'Coilcraft drop is relative to its own zero-bias value. Initial tolerance and DC-current drop must be combined. The30pct-drop current is a25C characteristic point, NOT a permitted operating current or guaranteed hot bound.',
            'actual_L_current_temperature_bound_verified': False},
        'manufacturer_sources': {
            'BQ24074': 'https://www.ti.com/lit/ds/symlink/bq24074.pdf',
            'TPS63070': 'https://www.ti.com/lit/ds/symlink/tps63070.pdf',
            'Q1_DMP2035U': 'https://www.diodes.com/datasheet/download/DMP2035U.pdf',
            'Q2_Q3_2N7002': 'https://assets.nexperia.com/documents/data-sheet/2N7002.pdf',
            'L1_full_ordering': 'https://www.coilcraft.com/en-us/products/power/high-voltage-inductors/xfl/xfl4020/xfl4020-152/',
            'C9_C17_renamed': 'https://ds.yuden.co.jp/TYCOMPAS/eu/detail?pn=TMK107BBJ106MA-T&u=M',
            'C12_renamed': 'https://ds.yuden.co.jp/TYCOMPAS/or/detail?pn=MSAST105SB7104MFNB25&u=M'},
        'power_and_battery_qualified': False,
        'production_modified_by_tool': False,
        'physical_tests_performed': False,
        'manufacturing_ready': False}


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    guarded = [H/'schematics/power.kicad_sch', H/'popcalc.kicad_pcb']
    before = {str(p.relative_to(ROOT)): sha(p) for p in guarded}
    target = output/'production.net'
    command = [str(settings()/'kicad-cli.exe'), 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', str(target), str(H/'popcalc.kicad_sch')]
    run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf8', errors='replace')
    (output/'export.log').write_text(run.stdout+run.stderr, encoding='utf8')
    if run.returncode:
        raise RuntimeError('Current netlist export failed')
    topology = prove_topology(load(target))
    result = calculations(topology['capacitor_nominal_uF'])
    result.update(topology=topology, command=command, source_hashes=before, netlist_sha256=sha(target))
    after = {str(p.relative_to(ROOT)): sha(p) for p in guarded}
    if before != after:
        raise RuntimeError('Power/PCB source changed during read-only screen; rerun after concurrent edits settle')
    (output/'report.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'status': 'DESIGN_IN_PROGRESS', 'source_topology_checked': True,
                      'NTC_simple_passive_correction_possible': result['NTC']['new_passive_window_proof']['simple_series_parallel_correction_possible_under_model'],
                      'capacitor_status': result['TPS_capacitance']['status'],
                      'report': str(output/'report.json'), 'PCB_modified': False, 'charging_enabled': False}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    main(parser.parse_args().output.resolve())
