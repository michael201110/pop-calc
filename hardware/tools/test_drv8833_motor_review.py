"""Verify exported KiCad netlist for the isolated, non-production motor review."""
import sys
import unittest
from pathlib import Path

from phase27_complete_endpoints import netlist_semantics


class MotorReviewTests(unittest.TestCase):
    def test_driver_connections(self):
        comps, nets = netlist_semantics(NETLIST)
        self.assertEqual(comps['R2'][0], '0R82 1% current sense')
        # TI xISEN threshold is 160..240 mV. With the review's 0.82 ohm
        # 1% resistor, this screens 193..296 mA (244 mA at nominal
        # threshold), below Pololu #2357's 400 mA stall-current figure.
        # This improves nominal headroom over 1 ohm, but the TI threshold
        # spread does not guarantee the 225 mA first-order 1.5 s estimate.
        r_min, r_max = .82 * .99, .82 * 1.01
        current_min_ma = 160 / r_max
        current_max_ma = 240 / r_min
        self.assertAlmostEqual(current_min_ma, 193.2, places=1)
        self.assertAlmostEqual(current_max_ma, 295.6, places=1)
        self.assertGreater(200 / .82, 225)
        self.assertLess(current_max_ma, 400)
        expected = {
            '/VCP': {('U1', '11'), ('C2', '1')},
            '/VM': {('U1', '12'), ('C2', '2'), ('C1', '1'), ('C4', '1'), ('J1', '1'), ('FL1', '1')},
            '/AISEN': {('U1', '3'), ('R2', '1')},
            '/VINT': {('U1', '14'), ('C3', '1'), ('FL2', '1')},
            '/MOTOR_A': {('U1', '2'), ('J2', '1')},
            '/MOTOR_B': {('U1', '4'), ('J2', '2')},
            '/NSLEEP_EXT': {('U1', '1'), ('J3', '3'), ('R1', '1')},
        }
        for name, members in expected.items():
            self.assertEqual(nets[name], members, name)
        self.assertTrue({('U1', '9'), ('U1', '10'), ('U1', '13'), ('U1', '17'), ('R2', '2')} <= nets['/GND'])
        for pin in ('5', '6', '7'):
            self.assertEqual(nets[f'unconnected-(U1-{"BOUT2" if pin == "5" else "BISEN" if pin == "6" else "BOUT1"}-Pad{pin})'], {('U1', pin)})


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python test_drv8833_motor_review.py EXPORTED_NETLIST')
    NETLIST = Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0]])
