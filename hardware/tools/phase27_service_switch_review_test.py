import math
import unittest
from phase27_service_switch_review import discharge


class DischargeTests(unittest.TestCase):
    def test_known_equilibrium(self):
        r=discharge(3,1e-6,1000,1000,2)
        self.assertAlmostEqual(r['final_voltage_V'],1.5)
        self.assertAlmostEqual(r['tau_s'],.0005)
        self.assertAlmostEqual(r['time_to_target_s'],.0005*math.log(3))

    def test_unreachable_threshold(self):
        self.assertIsNone(discharge(3,1e-6,1000,1000,1)['time_to_target_s'])

    def test_charge_equation_at_threshold(self):
        r=discharge(3.6,1e-6,9900,333.3,.25)
        reconstructed=r['final_voltage_V']+(3.6-r['final_voltage_V'])*math.exp(-r['time_to_target_s']/r['tau_s'])
        self.assertAlmostEqual(reconstructed,.25)

    def test_c_changes_time_not_initial_current(self):
        a=discharge(3,1e-6,10000,330,.25)
        b=discharge(3,2e-6,10000,330,.25)
        self.assertEqual(a['initial_current_A'],b['initial_current_A'])
        self.assertAlmostEqual(b['time_to_target_s'],2*a['time_to_target_s'])

    def test_invalid_zero_impedance(self):
        with self.assertRaises(AssertionError):discharge(3,1e-6,10000,0,.25)


if __name__=='__main__':unittest.main()
