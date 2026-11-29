"""Check the isolated TPS61088 study against its exported native netlist."""
import sys
import unittest
from pathlib import Path

from phase27_complete_endpoints import netlist_semantics


class TPS61088ReviewTests(unittest.TestCase):
    def test_ti_pin_and_mode_connections(self):
        comps, nets = netlist_semantics(NETLIST)
        self.assertEqual(comps['U1'][0], 'TPS61088RHLR')
        # NC pins 11/12 are grounded per TI's thermal recommendation. MODE
        # floats, selecting PFM and the Eq. 3 ILIM relationship.
        self.assertTrue({('U1', '11'), ('U1', '12'), ('U1', '20'), ('U1', '21')} <= nets['/GND'])
        self.assertEqual(nets['unconnected-(U1-MODE-Pad13)'], {('U1', '13')})
        # EN is externally accessible but has a local 100 kOhm pulldown.
        self.assertEqual(nets['/BST_EN'], {('U1', '2'), ('J3', '1'), ('R6', '1')})
        self.assertIn(('R6', '2'), nets['/GND'])

    def test_fsw_and_feedback_pin_assignments(self):
        comps, nets = netlist_semantics(NETLIST)
        self.assertEqual(nets['/FSW'], {('U1', '3'), ('R3', '1')})
        self.assertEqual(nets['/SW'], {('U1', '4'), ('U1', '5'), ('U1', '6'), ('U1', '7'),
                                      ('C4', '2'), ('L1', '2'), ('R3', '2')})
        self.assertEqual(nets['/FB'], {('U1', '17'), ('R1', '2'), ('R2', '1')})
        self.assertEqual(comps['R1'][0], '198k 1% feedback upper')
        self.assertEqual(comps['R2'][0], '49.9k 1% feedback lower')
        # TI Rev D §8.2.2.4 recommends typically at least 20 uA through
        # the divider. The 49.9k lower leg provides 24.13 uA nominal.
        vref = 1.204
        r_upper, r_lower = 198_000.0, 49_900.0
        self.assertAlmostEqual(vref / r_lower * 1e6, 24.128, places=3)
        self.assertAlmostEqual(vref * (1 + r_upper / r_lower), 5.981, places=3)
        self.assertEqual(nets['/ILIM'], {('U1', '19'), ('R4', '1')})

    def test_compensation_topology_matches_ti_figure_8_1(self):
        _, nets = netlist_semantics(NETLIST)
        # TI: R5-C5 series branch from COMP to AGND, with C8 across R5.
        # Here C10 is TI C5; C11 is TI C8 because output bank uses C8 already.
        self.assertEqual(nets['/COMP'], {('U1', '18'), ('R5', '1'), ('C11', '1')})
        self.assertEqual(nets['/COMP_Z'], {('R5', '2'), ('C10', '1'), ('C11', '2')})
        self.assertIn(('C10', '2'), nets['/GND'])
        self.assertNotIn(('C11', '2'), nets['/GND'])

    def test_current_limit_matches_selected_mode(self):
        comps, _ = netlist_semantics(NETLIST)
        r_ilim = 390_000.0
        pfm_typical = 1_190_000.0 / r_ilim
        # TI Rev D 7.3.4 warns the worst-case minimum may be 1.3 A below
        # the Equation 3 calculated value. Include high-side resistor error.
        pfm_minimum_screen = 1_190_000.0 / (r_ilim * 1.01) - 1.3
        forced_pwm_typical = pfm_typical - 1.6
        self.assertEqual(comps['R4'][0], '390k ILIM; 3.05A typ / >=1.72A screen in PFM')
        self.assertAlmostEqual(pfm_typical, 3.051, places=3)
        self.assertAlmostEqual(pfm_minimum_screen, 1.721, places=3)
        self.assertAlmostEqual(forced_pwm_typical, 1.451, places=3)
        # The 1.23 A peak-current estimate is only a first-pass screen; the
        # worst-case ILIM screen is above it, but coilcraft Isat is typical.
        self.assertGreater(pfm_minimum_screen, 1.23)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python test_tps61088_motor_boost_review.py EXPORTED_NETLIST')
    NETLIST = Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0]])
