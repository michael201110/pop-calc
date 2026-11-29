"""Analytical TS model checks, not physical charger/NTC validation."""
import math
import unittest
from phase27_battery_ts import resistance, temperature, decision, screen


class ThermistorScreen(unittest.TestCase):
    def test_reference_and_roundtrip(self):
        self.assertEqual(resistance(25),10000)
        for t in [-20,0,25,45,60]:
            self.assertAlmostEqual(temperature(resistance(t)),t,places=10)

    def test_ntc_decreases(self):
        self.assertGreater(resistance(0),resistance(25))
        self.assertGreater(resistance(25),resistance(45))

    def test_ti_nominal_resistance(self):
        r=screen()
        self.assertAlmostEqual(r['nominal']['hot_R_ohm'],4000)
        self.assertAlmostEqual(r['nominal']['cold_R_ohm'],28000)
        self.assertAlmostEqual(resistance(r['nominal']['model_hot_C'])*75e-6,.3)

    def test_fixture_resistances_all_corners(self):
        for row in screen()['independent_corners']:
            for r,expect in [(3000,'HOT_OR_BOUNDARY'),(10000,'INSIDE_WINDOW'),(47000,'COLD_OR_BOUNDARY')]:
                self.assertEqual(decision(row['bias_A']*r,row['hot_V'],row['cold_V']),expect)

    def test_unsafe_to_claim_45_degree_cutoff(self):
        self.assertEqual(decision(resistance(50)*75e-6),'INSIDE_WINDOW')
        self.assertGreater(screen()['nominal']['model_hot_C'],45)

    def test_boundary_not_margin(self):
        self.assertEqual(decision(.3),'HOT_OR_BOUNDARY')
        self.assertEqual(decision(2.1),'COLD_OR_BOUNDARY')

    def test_invalid_values(self):
        for x in [0,-1,math.nan,math.inf]:
            with self.assertRaises(ValueError):temperature(x)
        with self.assertRaises(ValueError):resistance(-273.15)
        with self.assertRaises(ValueError):decision(math.nan)

    def test_no_qualification_from_model(self):
        r=screen()
        for key in ['charging_enabled','physical_tested','manufacturing_release','temperature_curve_manufacturer_verified']:
            self.assertFalse(r[key])


if __name__=='__main__':
    unittest.main(verbosity=2)
