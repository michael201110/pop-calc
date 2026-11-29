"""Analytical/reference tests; all capacitance bounds here are synthetic."""
import json
from pathlib import Path
import unittest
from phase27_capacitor_budget import evaluate, PLAN, OUTPUT, INPUT, capacitance

NOMINAL = {**{x: 10.0 for x in INPUT}, **{x: 22.0 for x in OUTPUT[:-1]}, 'C17': 10.0}


def fixture():
    return {ref: {'kind': 'SIMULATED_BOUND', 'source': 'Analytical test fixture; no hardware',
                  'condition_scope': 'Synthetic unit test only', 'min_effective_uF': 5 if ref in OUTPUT[:-1] else 3 if ref in INPUT[1:] else 0,
                  'max_effective_uF': NOMINAL[ref] * 1.2} for ref in NOMINAL}


class BudgetTests(unittest.TestCase):
    def test_nominal_labels_cannot_pass(self):
        r = evaluate(NOMINAL, {})
        self.assertEqual(r['status'], 'INCOMPLETE_EVIDENCE')
        self.assertEqual(r['nominal_output_uF'], 98)
        self.assertEqual(r['credited_output_min_uF'], 0)

    def test_provided_bounds_pass_only_numerical_screen(self):
        r = evaluate(NOMINAL, fixture())
        self.assertEqual(r['status'], 'NUMERICAL_BUDGET_PASS')
        self.assertEqual(r['required_output_effective_uF'], 18)
        self.assertEqual(r['credited_output_min_uF'], 20)
        self.assertFalse(r['manufacturing_release'])
        self.assertFalse(r['loop_stability_qualified'])
        self.assertFalse(r['physical_tested_by_tool'])

    def test_four_bulk_parts_at20percent_retention_fail(self):
        f = fixture()
        for ref in OUTPUT[:-1]:
            f[ref]['min_effective_uF'] = 4.4
        r = evaluate(NOMINAL, f)
        self.assertAlmostEqual(r['credited_output_min_uF'], 17.6)
        self.assertEqual(r['status'], 'NUMERICAL_BUDGET_FAIL')

    def test_ratio_boundary(self):
        f = fixture()
        for ref in OUTPUT[:-1]:
            f[ref]['min_effective_uF'] = 4.5
        self.assertTrue(evaluate(NOMINAL, f)['numerical_budget_pass'])
        f['C13']['min_effective_uF'] = 4.49
        self.assertFalse(evaluate(NOMINAL, f)['numerical_budget_pass'])

    def test_typical_curve_is_not_a_minimum(self):
        f = fixture()
        for row in f.values():
            row['kind'] = 'TYPICAL_CURVE'
        self.assertEqual(evaluate(NOMINAL, f)['status'], 'INCOMPLETE_EVIDENCE')

    def test_missing_output_upper_bound_is_incomplete(self):
        f = fixture()
        f['C17']['max_effective_uF'] = None
        self.assertEqual(evaluate(NOMINAL, f)['status'], 'INCOMPLETE_EVIDENCE')

    def test_output_ceiling_is_checked(self):
        f = fixture()
        f['C13']['max_effective_uF'] = 500
        self.assertEqual(evaluate(NOMINAL, f)['status'], 'NUMERICAL_BUDGET_FAIL')

    def test_input_shortfall(self):
        f = fixture()
        f['C10']['min_effective_uF'] = f['C11']['min_effective_uF'] = 2
        self.assertEqual(evaluate(NOMINAL, f)['status'], 'NUMERICAL_BUDGET_FAIL')

    def test_extended_low_duty_requires40_effective(self):
        p = dict(PLAN, Vout_min_V=3.3, Vin_max_V=16)
        f = fixture()
        r = evaluate(NOMINAL, f, p)
        self.assertEqual(r['required_output_effective_uF'], 40)
        self.assertFalse(r['numerical_budget_pass'])
        for ref in OUTPUT[:-1]:
            f[ref]['min_effective_uF'] = 10
        self.assertTrue(evaluate(NOMINAL, f, p)['numerical_budget_pass'])

    def test_below20percent_duty_not_saved_by_more_C(self):
        p = dict(PLAN, Vout_min_V=2.5, Vin_max_V=16)
        f = fixture()
        for ref in OUTPUT[:-1]:
            f[ref]['min_effective_uF'] = 10
        r = evaluate(NOMINAL, f, p)
        self.assertFalse(r['duty_screen_pass'])
        self.assertEqual(r['status'], 'NUMERICAL_BUDGET_FAIL')

    def test_inductance_limits(self):
        self.assertEqual(evaluate(NOMINAL, fixture(), dict(PLAN, L_max_uH=3))['status'], 'NUMERICAL_BUDGET_FAIL')
        with self.assertRaises(ValueError):
            evaluate(NOMINAL, fixture(), dict(PLAN, L_min_uH=2))

    def test_invalid_provenance_units_and_bounds(self):
        for change in [{'min_effective_uF': -1}, {'min_effective_uF': float('nan')},
                       {'min_effective_uF': True}, {'max_effective_uF': 1},
                       {'source': None}, {'condition_scope': None}, {'kind': 'CERTIFIED_BECAUSE_NOMINAL'}]:
            f = fixture()
            f['C13'].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(NOMINAL, f)
        with self.assertRaises(ValueError):
            capacitance('22mF')
        with self.assertRaises(ValueError):
            evaluate(NOMINAL, dict(fixture(), C99=fixture()['C13']))


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BudgetTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    out = Path('D:/popcalc-offload/phase27-capacitor-review')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'analytical-tests.json').write_text(json.dumps({
        'tests': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
        'input_kind': 'SYNTHETIC; not measured capacitor data', 'physical_tested': False}, indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
