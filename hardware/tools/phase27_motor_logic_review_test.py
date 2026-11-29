"""Fault injection into the actual exported candidate circuit connectivity."""
import copy
import unittest
from phase27_motor_logic_review import P, A, B, validate_nodes
from kicad_native import sx, one, children


class MotorLogicContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = sx.loads((P / 'evidence/review.net').read_text())
        cls.nodes = {(one(n, 'ref')[1], str(one(n, 'pin')[1])): one(net, 'name')[1].removeprefix('/')
                     for net in one(tree, 'nets')[1:] for n in children(net, 'node')}

    def test_exported_contract(self):
        validate_nodes(self.nodes)

    def test_fault_injection(self):
        mutations = [
            ('reversed step direction', ('U901', '1'), 'GND'),
            ('reversed fault direction', ('U901', '8'), A),
            ('wrong translator domain', ('U901', '16'), B),
            ('raw slow fault bypass', ('U901', '11'), 'FAULT_RAW_OD_N'),
            ('raw slow OE bypass', ('U901', '9'), 'HOST_TRANSLATE_OE_N'),
            ('gate drives shared open drain', ('U902', '4'), 'FAULT_RAW_OD_N'),
            ('gate powered by wrong rail', ('U903', '5'), B),
            ('OE defaults on', ('R908', '2'), 'GND'),
            ('motor request defaults on', ('R903', '2'), A),
            ('undriven fault floats', ('R904', '2'), A),
            ('button never changes state', ('R911', '2'), 'GND'),
            ('wrong bypass domain', ('C901', '1'), B),
        ]
        for name, pin, net in mutations:
            with self.subTest(name=name):
                broken = copy.copy(self.nodes); broken[pin] = net
                with self.assertRaises(AssertionError):
                    validate_nodes(broken)


if __name__ == '__main__':
    unittest.main(verbosity=2)
