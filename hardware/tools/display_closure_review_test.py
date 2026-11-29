"""Focused checks for the isolated display reset corner screen."""
import unittest

from display_closure_review import reset_calculations


class DisplayResetScreenTests(unittest.TestCase):
    def setUp(self):
        self.result = reset_calculations()

    def test_q901_base_drive_covers_datasheet_test_point(self):
        self.assertGreaterEqual(
            float(self.result['Q901_base_current_min_at_1p65V_A']), 0.0005)

    def test_reset_low_margin_and_edge_current(self):
        self.assertLess(
            float(self.result['low_state_worst_case_screen_V_at_1p65V']),
            float(self.result['ST7701S_VIL_max_at_1p65V_V']))
        self.assertLess(
            float(self.result['Q901_total_sink_current_conservative_sum_at_3p3V_A']),
            0.010)

    def test_release_and_assert_crossings_fit_host_timing_screens(self):
        t70 = float(self.result['time_to_70pct_bounds_s'][1])
        t_low = float(self.result['low_edge_to_VIL_time_example_s'])
        self.assertLess(t70, 0.003)
        self.assertLess(t_low, 0.0001)

    def test_panel_load_includes_base_bias_and_pullup(self):
        self.assertLess(
            float(self.result['total_panel_IOVCC_load_max_screen_A']), 0.006)

    def test_gpio32_gate_drive_is_only_an_unloaded_screen(self):
        drive = self.result['Q902_gate_drive_screen']
        self.assertEqual(drive['DMN3200U_RDS_on_test_VGS_V'], '1.5')
        self.assertEqual(drive['DMN3200U_RDS_on_max_ohm_at_test'],
                         '.2 at ID=0.67A, TA=25C short pulse')
        self.assertEqual(float(drive['nominal_unloaded_VOH_screen_V']), 2.64)
        self.assertAlmostEqual(float(drive['nominal_unloaded_screen_margin_V']), 1.14)
        self.assertAlmostEqual(
            float(drive['minimum_bank_rail_for_unloaded_screen_V']), 1.875)
        self.assertAlmostEqual(float(drive['R901_current_at_1p5V_A']), 1.5/9900)
        self.assertAlmostEqual(float(drive['R901_current_at_3p3V_A']), 3.3/9900)
        self.assertAlmostEqual(
            float(drive['gate_voltage_loss_screen_from_IGSS_and_R901_max_V']), .0505)
        self.assertEqual(drive['DMN3200U_IDSS_max_A_at_datasheet_test_condition'],
                         '1e-6 at VDS=30V, VGS=0V')
        self.assertIn('NOT GUARANTEED', drive['qualification'])


if __name__ == '__main__':
    unittest.main()
