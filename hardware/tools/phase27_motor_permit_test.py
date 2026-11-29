"""Ideal event tests for the isolated candidate, explicitly not SPICE/hardware.

The MCU supplies no update/heartbeat in these models. Expiry is a separate timer
event. No gate delays, metastability, brownouts or mechanical forces are modeled.
"""
import copy
import math
import unittest
from phase27_motor_permit_review import P, RAIL, validate_nodes, timing
from kicad_native import sx, one, children


class PermitModel:
    def __init__(self, window_us=4194304):
        self.window_us = window_us
        self.now = 0
        self.arm = False
        self.safe = False
        self.q = False
        self.window = False
        self.deadline = None

    def settle(self, timeout_edge=False):
        # Stable asynchronous inputs: CLR=SAFE, PRE=ARM OR NOT SAFE.
        # Both asynch inputs are never LOW at a *stable* truth-table point.
        if not self.safe:
            self.q = False
        elif not self.arm:
            self.q = True
        elif timeout_edge:
            self.q = False  # Rising NOT WINDOW clocks D=0.

    def event(self, now, arm=None, safe=None):
        if now < self.now:
            raise ValueError('model clock must be monotonic')
        self.now = now
        if self.window and self.deadline is not None and now >= self.deadline:
            self.window = False
            self.settle(timeout_edge=True)
        old_arm = self.arm
        if safe is not None:
            self.safe = safe
        if arm is not None:
            self.arm = arm
        # LTC6993-1 ignores retriggers during its active window.
        if self.arm and not old_arm and not self.window:
            self.window = True
            self.deadline = now + self.window_us
        self.settle()
        return self.arm and self.q and self.window


class MotorPermitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        netlist = P / 'evidence/review.net'
        if not netlist.exists():
            cls.nodes = None
            cls.components = {}
            return
        tree = sx.loads(netlist.read_text())
        cls.nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1].removeprefix('/')
                     for net in one(tree, 'nets')[1:] for n in children(net, 'node')}
        cls.components = {one(c, 'ref')[1]: c for c in one(tree, 'components')[1:]}

    def start(self, duration=4194304):
        m = PermitModel(duration)
        self.assertFalse(m.event(0, arm=False, safe=True))
        self.assertTrue(m.event(100, arm=True))
        return m

    def test_exported_netlist(self):
        if self.nodes is None:
            self.skipTest('KiCad netlist not exported; model-only checks do not prove connectivity')
        validate_nodes(self.nodes)
        self.assertTrue(one(self.components['U1001'], 'value')[1].startswith('LTC6993IS6-1#TRMPBF'))
        self.assertTrue(one(self.components['R1001'], 'value')[1].startswith('100k 1%'))
        self.assertTrue(one(self.components['R1002'], 'value')[1].startswith('1M 1%'))
        self.assertTrue(one(self.components['R1003'], 'value')[1].startswith('887k 1%'))

    def test_held_arm_times_out_without_firmware(self):
        m = self.start(); end = m.deadline
        self.assertTrue(m.event(end - 1))
        self.assertFalse(m.event(end))
        self.assertFalse(m.event(end * 1000))
        self.assertFalse(m.q)

    def test_rapid_retriggers_cannot_extend_active_window(self):
        m = self.start(); end = m.deadline
        for i in range(1, 2001):
            self.assertFalse(m.event(100 + i * 1000, arm=False))
            self.assertTrue(m.event(101 + i * 1000, arm=True))
            self.assertEqual(m.deadline, end)
        self.assertFalse(m.event(end))

    def test_fault_pulse_latches_until_explicit_disarm(self):
        m = self.start()
        self.assertFalse(m.event(200, safe=False))
        self.assertFalse(m.event(201, safe=True))
        self.assertFalse(m.event(2000000))
        self.assertFalse(m.q)

    def test_explicit_rearm_after_window(self):
        m = self.start(); end = m.deadline
        self.assertFalse(m.event(end + 1))
        self.assertFalse(m.event(end + 100, arm=False))
        self.assertTrue(m.event(end + 200, arm=True))
        self.assertEqual(m.deadline, end + 200 + m.window_us)

    def test_persistent_fault_blocks_new_arms(self):
        m = PermitModel(); m.event(0, safe=False)
        for i in range(10):
            self.assertFalse(m.event(i * 10000000, arm=False))
            self.assertFalse(m.event(i * 10000000 + 1, arm=True))

    def test_disarm_removes_permit_before_window_expires(self):
        m = self.start()
        end = m.deadline
        self.assertFalse(m.event(101, arm=False))
        self.assertTrue(m.window)
        # Important usability limit: cancelling does not reset this timer IC.
        # A quick reverse/new arm only gets the remaining old time budget.
        self.assertTrue(m.event(1000000, arm=True))
        self.assertEqual(m.deadline, end)
        self.assertFalse(m.event(end))

    def test_open_safety_boundary_defaults_inhibited(self):
        m = PermitModel()
        self.assertFalse(m.event(0, arm=True, safe=False))
        self.assertFalse(m.event(10000000))
        if self.nodes is not None:
            self.assertEqual(self.nodes['R1005', '2'], 'GND')
        self.assertFalse(m.event(10000001, safe=True))

    def test_tolerance_corners_bound_frozen_mcu(self):
        t = timing()
        for duration in (math.floor(t['screened_min_s'] * 1e6),
                         math.ceil(t['screened_max_s'] * 1e6)):
            m = self.start(duration)
            # No MCU activity between start and this independent expiry event.
            self.assertFalse(m.event(m.deadline + 1000000))

    def test_open_rset_counterexample_is_reported(self):
        m = self.start()
        # ADI pin description: ISET below about500nA halts the oscillator and
        # can leave an active pulse indefinitely HIGH. Permanent fault only;
        # recovery/count resumption is deliberately not modeled here.
        m.deadline = None
        self.assertTrue(m.event(60000000))
        # A real independent safety-input trip is still effective, if supplied.
        self.assertFalse(m.event(60000001, safe=False))

    def test_divider_initial_tolerance_not_near_polarity_boundary(self):
        for corner in timing()['divider_initial_tolerance_corners']:
            self.assertGreater(corner['ratio'], .45375)
            self.assertLess(corner['ratio'], .48375)
            self.assertLess(corner['ratio'], .5)

    def test_backwards_model_time_is_rejected(self):
        m = self.start()
        with self.assertRaises(ValueError):
            m.event(99)

    def test_injected_wiring_faults_are_rejected(self):
        if self.nodes is None:
            self.skipTest('KiCad netlist not exported; wiring fault injections unavailable')
        mutations = [('U1002', '2', RAIL), ('U1002', '1', 'WINDOW_H'),
                     ('U1002', '6', RAIL), ('U1002', '7', 'GND'),
                     ('U1005', '6', RAIL), ('R1004', '2', RAIL),
                     ('R1005', '2', RAIL), ('R1001', '2', RAIL)]
        for ref, pin, net in mutations:
            with self.subTest(ref=ref, pin=pin):
                bad = copy.copy(self.nodes); bad[ref, pin] = net
                with self.assertRaises(AssertionError):
                    validate_nodes(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
