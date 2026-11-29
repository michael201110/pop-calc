import unittest
from camera_i2c_margin_screen import screen


class MarginScreenTests(unittest.TestCase):
    def test_corner_uses_max_resistance_for_rise_and_min_for_current(self):
        r=screen(2200,.01,3.5055,300)
        self.assertAlmostEqual(r['r_min_ohm'],2178)
        self.assertAlmostEqual(r['r_max_ohm'],2222)
        self.assertAlmostEqual(r['zero_volt_sink_current_mA'],1.6095,places=3)
        self.assertAlmostEqual(r['max_total_capacitance_pF_for_rise_limit'],159.35,places=1)

    def test_slow_mode_allows_more_capacitance(self):
        fast=screen(2200,.01,3.5055,300)['max_total_capacitance_pF_for_rise_limit']
        slow=screen(2200,.01,3.5055,1000)['max_total_capacitance_pF_for_rise_limit']
        self.assertAlmostEqual(slow/fast,1000/300)
        self.assertEqual(screen(2200,.01,3.5055,1000)['max_capacitance_pF_after_400pF_bus_limit'],400)

    def test_invalid_parameters(self):
        for params in [(0,.01,3.3,300),(2200,1,3.3,300),(2200,.01,0,300),(2200,.01,3.3,0)]:
            with self.assertRaises(ValueError):screen(*params)


if __name__=='__main__':unittest.main()
