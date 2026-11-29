"""Native-netlist integration regressions, with deliberately ideal timing.

These tests reject cross-sheet bypasses and reproduce known limitations. They
are not SPICE, force/stop-distance validation, or powered hardware testing.
"""
import argparse
import itertools
import sys
import unittest
from pathlib import Path

from camera_motor_closure import load_net, validate_combined, REMOVED
from phase27_dual_timer_test import DualWindow
from kicad_native import one

NETLIST = Path('D:/popcalc-offload/camera-motor-closure-20261026/combined.net')


def safety_from_actual_pin_nets(nodes, direction, upper_clear, lower_clear,
                                driver_fault_n=True, force_power_ok=False):
    values = {'GND': False, 'LOGIC_3V3_REVIEW': True,
              'DRIVER_DIR': direction, 'UP_RAW': upper_clear,
              'DOWN_RAW': lower_clear, 'FAULT_FAST_N': driver_fault_n,
              'POWER_FORCE_OK_FAST_H': force_power_ok}
    # Stable ideal Schmitt values only; excludes hysteresis, voltage thresholds,
    # propagation, rail ramps and the physical switch's actuation behavior.
    for inp, out in [('1', '6'), ('3', '4')]:
        values[nodes['U1201', out]] = values[nodes['U1201', inp]]
    choice = '1' if values[nodes['U1202', '6']] else '3'
    values[nodes['U1202', '4']] = values[nodes['U1202', choice]]
    return all(values[nodes['U1203', pin]] for pin in ['1', '3', '6'])


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Missing exports must fail; never silently downgrade to model-only.
        cls.nodes, cls.components = load_net(NETLIST)

    def test_actual_joined_native_netlist(self):
        validate_combined(self.nodes, set(self.components))
        self.assertEqual(len(self.components), 68)
        for ref in ['U1001', 'U1006']:
            self.assertTrue(str(one(self.components[ref], 'value')[1]).startswith('LTC6993IS6-1#TRMPBF'))
        self.assertTrue(str(one(self.components['U601'], 'value')[1]).startswith('STSPIN220'))

    def test_duplicate_reconciliation_and_unrelated_side_button_removed(self):
        self.assertFalse(set(REMOVED) & set(self.components))
        self.assertEqual((self.nodes['R910', '1'], self.nodes['R910', '2']),
                         ('LOGIC_3V3_REVIEW', 'FAULT_RAW_OD_N'))
        self.assertEqual(self.nodes['C905', '1'], 'FAULT_RAW_OD_N')

    def test_cross_sheet_wiring_faults_are_rejected(self):
        mutations = [
            ('U601', '14', 'ARM_3V3'), ('U601', '13', 'FAULT_FAST_N'),
            ('U901', '11', 'FAULT_RAW_OD_N'), ('U901', '1', 'GND'),
            ('U901', '16', 'LOGIC_3V3_REVIEW'), ('U902', '2', 'FAULT_FAST_N'),
            ('U1006', '3', 'TIMER_A_SET'), ('U1006', '4', 'TIMER_A_DIV'),
            ('U1005', '4', 'ARM_3V3'), ('U1002', '6', 'FAULT_FAST_N'),
            ('U1202', '1', 'DOWN_CLEAR_H'), ('U1202', '6', 'HOST_DIR'),
            ('U1203', '3', 'FAULT_RAW_OD_N'), ('U1203', '6', 'LOGIC_3V3_REVIEW'),
            ('U601', '17', 'MOTOR_VS_REVIEW'), ('U601', '6', 'LOGIC_3V3_REVIEW'),
            ('R1006', '2', 'LOGIC_3V3_REVIEW'), ('R1207', '2', 'LOGIC_3V3_REVIEW'),
        ]
        for ref, pin, net in mutations:
            with self.subTest(ref=ref, pin=pin, net=net):
                bad = dict(self.nodes); bad[ref, pin] = net
                with self.assertRaises(AssertionError):
                    validate_combined(bad, set(self.components))

    def test_an_invented_force_source_or_duplicate_pull_is_rejected(self):
        bad = dict(self.nodes); bad['U9999', '4'] = 'POWER_FORCE_OK_FAST_H'
        with self.assertRaises(AssertionError):
            validate_combined(bad, set(self.components) | {'U9999'})
        with self.assertRaises(AssertionError):
            validate_combined(self.nodes, set(self.components) | {'R608'})

    def test_all_32_steady_endpoint_direction_fault_and_force_states(self):
        for direction, up, down, fault_n, force in itertools.product([False, True], repeat=5):
            with self.subTest(direction=direction, up=up, down=down, fault=fault_n, force=force):
                self.assertEqual(safety_from_actual_pin_nets(self.nodes, direction, up, down, fault_n, force),
                                 bool((up if direction else down) and fault_n and force))

    def test_missing_force_source_prevents_every_start(self):
        for direction, up, down in itertools.product([False, True], repeat=3):
            safe = safety_from_actual_pin_nets(self.nodes, direction, up, down)
            model = DualWindow(); model.event(0, arm=False, safe=safe)
            self.assertFalse(model.event(100, arm=True))
            self.assertFalse(model.event(100000000))

    def test_trip_bounce_and_direction_reversal_do_not_restart_held_arm(self):
        model = DualWindow()
        model.event(0, arm=False, safe=safety_from_actual_pin_nets(self.nodes, True, True, True, True, True))
        self.assertTrue(model.event(100, arm=True))
        self.assertFalse(model.event(101, safe=safety_from_actual_pin_nets(self.nodes, True, False, True, True, True)))
        for now in range(102, 120):
            self.assertFalse(model.event(now, safe=safety_from_actual_pin_nets(
                self.nodes, bool(now % 2), bool(now % 3), True, True, True)))
        self.assertFalse(model.event(120, safe=True))
        self.assertFalse(model.event(121, arm=False))
        self.assertTrue(model.event(122, arm=True))  # Deliberate recovery; only old remaining timer budget.
        self.assertEqual(model.deadlines, [4194404, 4194404])

    def test_each_single_open_timer_is_bounded_but_cancel_does_not_reset(self):
        for index in [0, 1]:
            model = DualWindow((1000, 1500)); model.event(0, arm=False, safe=True)
            self.assertTrue(model.event(100, arm=True)); model.break_rset(index)
            deadlines = list(model.deadlines)
            self.assertFalse(model.event(200, arm=False))
            self.assertTrue(model.event(300, arm=True))
            self.assertEqual(model.deadlines, deadlines)
            self.assertFalse(model.event(model.deadlines[1-index]))

    def test_both_open_timers_and_short_to_feed_are_retained_unsafe_counterexamples(self):
        model = DualWindow(); model.event(0, arm=False, safe=True); model.event(100, arm=True)
        model.break_rset(0); model.break_rset(1)
        self.assertTrue(model.event(1000000000))  # Known uncovered fault, NOT a safety pass.
        self.assertFalse(safety_from_actual_pin_nets(self.nodes, True, False, True, True, True))
        self.assertTrue(safety_from_actual_pin_nets(self.nodes, True, True, True, True, True))  # Short masks stop.


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--netlist', type=Path, default=NETLIST)
    args, remaining = parser.parse_known_args()
    NETLIST = args.netlist
    unittest.main(argv=[sys.argv[0], *remaining], verbosity=2)
