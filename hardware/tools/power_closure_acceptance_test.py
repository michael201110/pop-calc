"""Analytical regressions for the explicit conditional power closure models."""
import math
import unittest
from power_closure_acceptance import calculations, decay_time, passive_ntc_ratio, positive, enable_divider_screen
from phase27_battery_ts import resistance


class PowerClosureTests(unittest.TestCase):
    def test_passive_ntc_network_never_expands_cold_hot_ratio(self):
        cold, hot = resistance(0), resistance(45)
        maximum = cold/hot
        for series in [0, 1, 1000, 100000]:
            for parallel in [None, 1, 1000, 100000, 1e9]:
                self.assertLessEqual(passive_ntc_ratio(cold, hot, series, parallel), maximum+1e-12)

    def test_negative_series_would_be_required(self):
        cold, hot = resistance(0), resistance(45)
        self.assertLess(cold/hot, 7)
        self.assertLess((cold-7*hot)/6, 0)

    def test_R5_discharge_exists_without_Q3(self):
        self.assertAlmostEqual(decay_time(2.1, .3, 10000, 100e-9), .001*math.log(7))

    def test_constant_injection_can_prevent_target(self):
        self.assertIsNone(decay_time(2.1, .3, 10000, 100e-9, 30e-6))
        self.assertIsNone(decay_time(2.1, .3, 10000, 100e-9, 1e-3))

    def test_injection_increases_time(self):
        base = decay_time(2.1, .3, 10000, 100e-9)
        self.assertGreater(decay_time(2.1, .3, 10000, 100e-9, 1e-6), base)

    def test_RC_model_matches_known_e_fold(self):
        self.assertAlmostEqual(decay_time(math.e, 1, 1, 1), 1)

    def test_invalid_inputs_rejected(self):
        for value in [True, 0, -1, float('inf'), float('nan')]:
            with self.assertRaises(ValueError): positive(value)
        with self.assertRaises(ValueError): passive_ntc_ratio(1, 2)
        with self.assertRaises(ValueError): passive_ntc_ratio(2, 1, -1)
        with self.assertRaises(ValueError): passive_ntc_ratio(2, 1, 0, 0)
        with self.assertRaises(ValueError): decay_time(1, 2, 1, 1)
        with self.assertRaises(ValueError): decay_time(2, 1, 1, 1, -1)

    def test_report_keeps_unproven_gates_false(self):
        nominal = {'C9': 10, 'C10': 10, 'C11': 10, 'C13': 22, 'C14': 22, 'C15': 22, 'C16': 22, 'C17': 10}
        data = calculations(nominal)
        self.assertEqual(data['TPS_capacitance']['status'], 'INCOMPLETE_EVIDENCE')
        self.assertFalse(data['charge_inhibit']['charging_enabled'])
        self.assertFalse(data['physical_tests_performed'])
        self.assertFalse(data['manufacturing_ready'])
        self.assertTrue(data['ADC_poweroff']['existing_R5_is_already_a_passive_discharge_path'])
        self.assertFalse(data['ADC_poweroff']['rail_collapse_injection_qualified'])
        self.assertAlmostEqual(data['charge_inhibit']['minimum_SYS_RAW_for_static_CE_high_V'], 1.501)
        charge = data['varta_56427201022_charge_current_screen']
        self.assertAlmostEqual(charge['programmed_fast_charge_max_A'], 975/(1780*.99))
        self.assertLess(charge['programmed_fast_charge_max_A'], charge['battery_max_continuous_charge_A'])
        self.assertTrue(charge['battery_candidate_only'])

    def test_enable_divider_includes_both_polarities_of_input_current(self):
        current = enable_divider_screen(1e6, 300e3)
        proposed = enable_divider_screen(110e3, 30e3)
        self.assertLess(current['falling_V'][0], 3.0)
        self.assertGreater(proposed['falling_V'][0], 3.0)
        self.assertGreater(proposed['rising_V'][1], proposed['falling_V'][1])
        with self.assertRaises(ValueError): enable_divider_screen(0, 300e3)


if __name__ == '__main__':
    unittest.main()
