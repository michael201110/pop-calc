"""Bounded analytical discharge/load review; never changes production files."""
from pathlib import Path
import hashlib
import json
import math
import sys
import sexpdata as sx
from phase27_key_pullups import ROOT, tag, digest
from phase27_discharge_parts import OUT, MPN, SOURCE


def crossing(v0, threshold, resistance, capacitance, injection=0):
    if resistance is None:
        return None
    assert resistance > 0 and capacitance > 0 and threshold > 0
    if v0 <= threshold:
        return 0.0
    equilibrium = injection * resistance
    if equilibrium >= threshold:
        return None
    return resistance * capacitance * math.log((v0 - equilibrium) / (threshold - equilibrium))


def main():
    current = '--current' in sys.argv
    baseline_dir = OUT / 'electrical-audit' if current else Path('D:/popcalc-offload/phase27-resistor-parts/electrical-audit')
    baseline = json.loads((baseline_dir / 'source-after.json').read_text())
    assert all(digest(ROOT / p) == h for p, h in baseline.items())
    net = json.loads((baseline_dir / 'connectivity.json').read_text())
    for r, u, cap in [('R43', 'U5', 'C19'), ('R44', 'U6', 'C21')]:
        assert net[r]['pins']['1'] == net[u]['pins']['6'] == net[cap]['pins']['1']
        assert net[r]['pins']['2'] == net[u]['pins']['5']
        assert net[cap]['pins']['2'] == 'GND'
    assert net['R45']['pins']['1'] == net['C6']['pins']['1'] == net['R4']['pins']['2'] == net['R5']['pins']['1']
    assert net['R45']['pins']['2'] == net['Q3']['pins']['3']
    assert net['R5']['pins']['2'] == net['Q3']['pins']['2'] == 'GND'
    source = OUT / 'vishay-crcw-hp.pdf'
    text = (OUT / 'vishay-crcw-hp.txt').read_text(encoding='utf8')
    assert 'CRCW0603' in text and '0.33 W' in text and '17-Mar-2026' in text
    specs = [{'MPN': MPN, 'verified': True, 'resistance_ohm': 100, 'case': '0603/1608',
              'source': str(source), 'pdf_sha256': digest(source),
              'ordering_evidence': 'Manufacturer PCN-DBR-00001-2025-REV-0 materials list, page2, exact MPN; read through web tool; direct archival download403',
              'ordering_evidence_url': 'https://www.tti.com/content/dam/ttiinc/products/PCN/Vishay/Vishay-PCN-DBR-00001-2025-REV-0.pdf',
              'rating': 'P70=.33W conditional on film temperature and assembled thermal performance; NOT a layout approval',
              'body_max_mm': [1.7, .95, .55], 'stock_price': 'Not refreshed; no order'}]
    spec_path = OUT / 'manufacturer-specs.json'
    if spec_path.exists():
        assert json.loads(spec_path.read_text(encoding='utf8')) == specs
    else:
        spec_path.write_text(json.dumps(specs, indent=2), encoding='utf8')
    rmin = 100 * (1 - .01 - .0001 * 45)
    rating = [{'voltage_V': v, 'R_min_ohm_screen_70C': rmin,
               'external_peak_current_max_A_if_passive_sink': v / rmin,
               'external_peak_W_if_passive_sink': v * v / rmin,
               'below_P70_0p33W_under_datasheet_thermal_conditions': v * v / rmin < .33,
               'ordinary_0p1W_continuous_screen_pass': v * v / rmin <= .1}
              for v in [3.3, 3.6, 5.5]]
    assert all(x['below_P70_0p33W_under_datasheet_thermal_conditions'] for x in rating)
    assert not any(x['ordinary_0p1W_continuous_screen_pass'] for x in rating)
    cases = []
    for c in [1e-6, 10e-6, 47e-6, 100e-6]:
        for inj in [0, .001, .003]:
            resistance = 124.0  # 100ohm nominal + TI24ohm TYPICAL, not a guaranteed bound
            cases.append({'C_uF_ASSUMED': c * 1e6, 'injection_mA_ASSUMED': inj * 1e3,
                          'R_total_ohm_TYPICAL_MODEL': resistance,
                          'time_3p6_to_0p3_s_MODEL': crossing(3.6, .3, resistance, c, inj),
                          'no_injection_capacitor_energy_J': .5 * c * 3.6 ** 2 if inj == 0 else None})
    checks = {'known_ln2_RC': math.isclose(crossing(2, 1, 100, 1e-6), 100e-6 * math.log(2), rel_tol=1e-12),
              'injection_blocks_threshold': crossing(3.6, .3, 124, 1e-6, .003) is None,
              'unavailable_sink_not_timed': crossing(3.6, .3, None, 1e-6) is None,
              'larger_cap_takes_longer': crossing(3.6, .3, 124, 100e-6) > crossing(3.6, .3, 124, 1e-6)}
    assert all(checks.values())
    land = Path('C:/Users/michael/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints/Resistor_SMD.pretty/R_0603_1608Metric.kicad_mod')
    tree = sx.loads(land.read_text(encoding='utf8'))
    pads = [x for x in tree if tag(x) == 'pad']
    assert len(pads) == 2
    centres = [next(x[1:3] for x in p if tag(x) == 'at') for p in pads]
    sizes = [next(x[1:3] for x in p if tag(x) == 'size') for p in pads]
    assert centres == [[-.825, 0], [.825, 0]] and sizes == [[.8, .95], [.8, .95]]
    result = {'status': 'ANALYTICAL RESISTOR SELECTION SCREEN; NOT SYSTEM QUALIFICATION',
              'candidate': MPN, 'references': ['R43', 'R44', 'R45'],
              'source_baseline_sha256': digest(baseline_dir / 'source-after.json'),
              'power_screens': rating, 'illustrative_RC_scenarios': cases, 'model_checks': checks,
              'nominal_ADC_C6_energy_at2p1V_J': .5 * 100e-9 * 2.1 ** 2,
              'existing_stock_land': {'sha256': digest(land), 'pad_centres_mm': centres, 'pad_sizes_mm': sizes,
                                      'gap_mm': .85, 'outer_length_mm': 2.45},
              'manufacturer_reflow_recommendation_mm': {'gap': .75, 'pad_length': .75, 'pad_width': 1, 'outer_length': 2.25},
              'land_review': 'Same nominal0603 package, but not exact vendor recommended land. Existing footprint is retained; assembler/thermal/centering review remains required.',
              'limits': ['5.5V is an explicit rating screen, not proof of actual supply/fault ceiling',
                         'R_internal assumed nonnegative for current/power bound; no inductive undershoot/overshoot model',
                         'P70 rating is conditional on assembled film temperature; board remains unrouted and unqualified',
                         'TI24ohm is typical only; no guaranteed maximum QOD discharge time is established',
                         'Total downstream capacitance and injection are unknown; scenario values are not selected camera/display specifications',
                         'QOD weakens on collapsing supply; unavailable-sink case is explicit',
                         '0.3V is an illustrative crossing target, not a universal safe GPIO or off-state voltage',
                         'Q3 low-gate-voltage behaviour and rail-collapse injection require physical checks',
                         'No powered or physical testing; no changed circuit, layout, battery charging or firmware'],
              'physical_tested': False}
    (OUT / ('discharge-screen-current.json' if current else 'discharge-screen.json')).write_text(json.dumps(result, indent=2), encoding='utf8')
    assert all(digest(ROOT / p) == h for p, h in baseline.items())
    print(json.dumps({'power_screens': rating, 'model_checks': checks, 'land_review': result['land_review']}))


if __name__ == '__main__':
    main()
