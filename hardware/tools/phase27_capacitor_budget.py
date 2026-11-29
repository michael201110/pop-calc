"""Source-bound TPS63070 capacitor budget, never a nominal-label qualification.

This evaluates supplied numerical bounds only. It cannot establish loop
stability, measured rail behaviour, lot guarantees or manufacturing readiness.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path('D:/popcalc-offload/phase27-discharge-parts/electrical-audit')
OUT = Path('D:/popcalc-offload/phase27-capacitor-review')
OUTPUT = ('C13', 'C14', 'C15', 'C16', 'C17')
INPUT = ('C9', 'C10', 'C11')
PLAN = {'L_min_uH': 1.05, 'L_max_uH': 1.8, 'Vin_max_V': 4.4,
        'Vout_min_V': 2.5,
        'note': 'Existing L/Vin planning bounds;2.5V is the converter operating-floor duty screen, NOT a predicted calculator rail or validated feedback-tolerance bound'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capacitance(value):
    match = re.match(r'^(\d+(?:\.\d+)?)uF(?:\s|$)', value)
    if not match:
        raise ValueError('Expected explicit uF value, got ' + value)
    return float(match[1])


def evaluate(nominal, evidence, plan=PLAN):
    if set(nominal) != set(INPUT + OUTPUT):
        raise ValueError('Missing or unexpected capacitor reference')
    if set(evidence) - set(nominal):
        raise ValueError('Unexpected evidence reference')
    for name in ['L_min_uH', 'L_max_uH', 'Vin_max_V', 'Vout_min_V']:
        if isinstance(plan[name], bool) or not isinstance(plan[name], (int, float)) or not math.isfinite(plan[name]) or plan[name] <= 0:
            raise ValueError('Invalid planning bound: ' + name)
    if plan['L_min_uH'] > plan['L_max_uH']:
        raise ValueError('Reversed inductance interval')
    credited = {}
    upper = {}
    unproven = []
    for ref in nominal:
        if nominal[ref] <= 0 or not math.isfinite(nominal[ref]):
            raise ValueError('Invalid nominal value')
        row = evidence.get(ref)
        if row is None or row.get('min_effective_uF') is None:
            credited[ref] = 0.0
            upper[ref] = None
            unproven.append(ref)
            continue
        value = row['min_effective_uF']
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('Invalid effective capacitance for ' + ref)
        if row.get('kind') == 'TYPICAL_CURVE':
            # A typical characteristic is not a minimum specification.
            credited[ref] = 0.0
            upper[ref] = None
            unproven.append(ref)
            continue
        if row.get('kind') not in {'SIMULATED_BOUND', 'MEASURED_BOUND', 'SUPPLIER_BOUND'}:
            raise ValueError('Evidence kind is missing/unsupported for ' + ref)
        if not row.get('source') or not row.get('condition_scope'):
            raise ValueError('Evidence source/conditions missing for ' + ref)
        maximum = row.get('max_effective_uF')
        if maximum is not None and (isinstance(maximum, bool) or not isinstance(maximum, (int, float)) or not math.isfinite(maximum) or maximum < value):
            raise ValueError('Invalid/reversed upper capacitance bound for ' + ref)
        credited[ref] = value
        upper[ref] = maximum
    required_out = max(15.0, 10 * plan['L_max_uH'])
    duty = min(1.0, plan['Vout_min_V'] / plan['Vin_max_V'])
    duty_rule = 'ordinary buck-duty screen'
    duty_ok = True
    if duty < .30:
        duty_rule = 'extended buck-duty screen requires >=40uF effective and0.7..1.8uH'
        required_out = max(required_out, 40.0)
        duty_ok = duty >= .20 and plan['L_min_uH'] >= .7 and plan['L_max_uH'] <= 1.8
    out_sum = sum(credited[x] for x in OUTPUT)
    in_sum = sum(credited[x] for x in INPUT)
    out_max = sum(upper[x] for x in OUTPUT) if all(upper[x] is not None for x in OUTPUT) else None
    inductance_ok = plan['L_min_uH'] >= .7 and plan['L_max_uH'] <= 2.8
    numerical_pass = out_sum >= required_out and in_sum >= 4.7 and duty_ok and inductance_ok and out_max is not None and out_max <= 470
    # Unknown evidence can be assigned zero for a conservative budget, but must
    # remain visible. Local C9/C17 selection, placement and lifetime stay open.
    known_failure = (not duty_ok or not inductance_ok or (out_max is not None and out_max > 470)
                     or (out_sum < required_out and not any(x in unproven for x in OUTPUT))
                     or (in_sum < 4.7 and not any(x in unproven for x in INPUT)))
    status = 'NUMERICAL_BUDGET_PASS' if numerical_pass else 'NUMERICAL_BUDGET_FAIL' if known_failure else 'INCOMPLETE_EVIDENCE'
    return {'status': status, 'plan': plan, 'ideal_buck_duty_screen': duty, 'duty_rule': duty_rule,
            'duty_screen_pass': duty_ok, 'required_output_effective_uF': required_out,
            'inductance_range_screen_pass': inductance_ok,
            'required_input_uF_conservative_screen': 4.7,
            'credited_output_min_uF': out_sum, 'credited_input_min_uF': in_sum,
            'supplied_output_max_uF': out_max, 'output_upper_bound_limit_uF': 470,
            'credited_per_reference_uF': credited, 'uncredited_or_unproven': sorted(unproven),
            'nominal_output_uF': sum(nominal[x] for x in OUTPUT),
            'nominal_input_uF': sum(nominal[x] for x in INPUT),
            'numerical_budget_pass': numerical_pass,
            'loop_stability_qualified': False, 'physical_tested_by_tool': False,
            'manufacturing_release': False,
            'limits': ['Only supplied bounds at declared conditions are evaluated; source authenticity/coverage are not independently certified',
                       'SIMULATED_BOUND data is not a manufacturer guarantee or physical measurement',
                       'Local bypass selection/placement, ESR/ripple, aging, temperature, bias, inrush and startup need independent checks',
                       'Passing LC/duty inequalities does not prove loop stability or load-step behaviour',
                       'All installed output parts need explicit upper bounds to screen the470uF ceiling',
                       'All input voltage, duty and inductance planning bounds require validation before release']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, help='Explicit per-reference effective-capacitance bounds JSON')
    parser.add_argument('--flash-pullups', action='store_true', help='Use the later four-pull-up metadata checkpoint')
    parser.add_argument('--flash-series', action='store_true', help='Use the later NOR series-resistor metadata checkpoint')
    args = parser.parse_args()
    baseline = Path('D:/popcalc-offload/phase27-flash-pullups/electrical-audit') if args.flash_pullups else BASELINE
    if args.flash_series: baseline = Path('D:/popcalc-offload/phase27-flash-series/electrical-audit')
    protected = json.loads((baseline / 'source-after.json').read_text())
    assert all(sha(ROOT / p) == h for p, h in protected.items()), 'Current source differs from protected checkpoint'
    nodes = json.loads((baseline / 'connectivity.json').read_text())
    nominal = {}
    for ref in INPUT + OUTPUT:
        expected = '/Power/SYS_RAW' if ref in INPUT else '/Power/REG_3V3'
        assert nodes[ref]['pins'] == {'1': expected, '2': 'GND'}, ref
        nominal[ref] = capacitance(nodes[ref]['value'])
    assert sum(nominal[x] for x in OUTPUT) == 98 and sum(nominal[x] for x in INPUT) == 30
    OUT.mkdir(parents=True, exist_ok=True)
    template = {ref: {'nominal_uF': nominal[ref], 'min_effective_uF': None,
                      'max_effective_uF': None,
                      'kind': 'UNQUALIFIED_TEMPLATE', 'source': None,
                      'condition_scope': 'Supply DC bias/temperature/aging/lot bounds, units and provenance; not nominal or typical-only data'}
                for ref in nominal}
    template_path = OUT / 'effective-capacitance-template.json'
    if not template_path.exists():
        template_path.write_text(json.dumps(template, indent=2), encoding='utf8')
    supplied = json.loads(args.evidence.read_text(encoding='utf8')) if args.evidence else {}
    result = evaluate(nominal, supplied)
    result.update({'source_checkpoint_sha256': sha(baseline / 'source-after.json'),
                   'evidence_file': str(args.evidence) if args.evidence else None,
                   'evidence_sha256': sha(args.evidence) if args.evidence else None,
                   'source_nominal_uF': nominal, 'production_modified': False})
    path = OUT / ('capacitor-budget-supplied.json' if args.evidence else 'capacitor-budget-unqualified.json')
    path.write_text(json.dumps(result, indent=2), encoding='utf8')
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    print(json.dumps(result, indent=2))
    return 0 if result['numerical_budget_pass'] else 2 if result['status'] == 'INCOMPLETE_EVIDENCE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
