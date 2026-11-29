import unittest
from battery_window_candidate_screen import corners, result


class BatteryWindowScreenTest(unittest.TestCase):
    def test_nominal_screen_and_explicit_inhibit(self):
        data = result()
        self.assertTrue(data['assumed_model_hot_trip_at_45C'])
        self.assertTrue(data['assumed_model_cold_trip_at_0C'])
        self.assertTrue(data['assumed_model_25C_inside_window'])
        self.assertFalse(data['qualified'])

    def test_model_does_not_hide_beta_sensitivity(self):
        data = result()
        self.assertGreater(data['illustrative_5pct_beta_sensitivity_hot_max_V'], .387)
        self.assertTrue(data['beta_sensitivity_is_not_manufacturer_specification'])

    def test_increasing_temperature_decreases_ts(self):
        self.assertGreater(min(x[0] for x in corners(0)), max(x[0] for x in corners(45)))


if __name__ == '__main__':
    unittest.main()
