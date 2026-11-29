"""Native-netlist checks for the isolated motor disconnect topology study."""
from pathlib import Path
import json
import sys
import unittest
import sexpdata as sx


def tag(x):
    return str(x[0]) if isinstance(x, list) and x else ''


def children(x, key):
    return [item for item in x if tag(item) == key]


def one(x, key):
    return next(item for item in x if tag(item) == key)


class ReverseDisconnectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = sx.loads(NETLIST.read_text(encoding='utf8'))
        cls.nets = {}
        cls.nodes = {}
        for net in children(one(tree, 'nets'), 'net'):
            name = str(one(net, 'name')[1]).removeprefix('/')
            cls.nets[name] = set()
            for node in children(net, 'node'):
                ref, pin = str(one(node, 'ref')[1]), str(one(node, 'pin')[1])
                cls.nets[name].add((ref, pin))
                cls.nodes[ref, pin] = name
        cls.erc = json.loads(ERC.read_text(encoding='utf8'))

    def test_back_to_back_fets_block_in_both_directions_by_topology(self):
        self.assertEqual(self.nodes['Q1', '2'], 'FET_SOURCE')
        self.assertEqual(self.nodes['Q2', '2'], 'FET_SOURCE')
        self.assertEqual(self.nodes['Q1', '3'], 'BOOST_6V')
        self.assertEqual(self.nodes['Q2', '3'], 'DRIVER_VM')
        self.assertEqual(self.nodes['Q1', '1'], 'FET_GATE')
        self.assertEqual(self.nodes['Q2', '1'], 'FET_GATE')
        # Q3 is an NPN low-side gate sink: pin 2 collector, pin 3 emitter.
        self.assertEqual(self.nodes['Q3', '2'], 'FET_GATE')
        self.assertEqual(self.nodes['Q3', '3'], 'GND')
        # Pull-up makes the off-state gate follow the joined sources; request
        # has a default-low base path. These checks prove connectivity only.
        self.assertEqual(self.nodes['R1', '1'], 'FET_GATE')
        self.assertEqual(self.nodes['R1', '2'], 'FET_SOURCE')
        self.assertEqual(self.nodes['R2', '1'], 'DISC_EN_REQ')
        self.assertEqual(self.nodes['R2', '2'], 'GATE_SINK_BASE')
        self.assertEqual(self.nodes['R3', '1'], 'GATE_SINK_BASE')
        self.assertEqual(self.nodes['R3', '2'], 'GND')

    def test_sleep_default_and_motor_side_regen_path_are_explicit(self):
        self.assertEqual(self.nodes['R4', '1'], 'NSLEEP_EXT')
        self.assertEqual(self.nodes['R4', '2'], 'GND')
        self.assertEqual(self.nodes['D1', '1'], 'DRIVER_VM')
        self.assertEqual(self.nodes['D1', '2'], 'GND')
        self.assertEqual(self.nodes['C1', '1'], 'DRIVER_VM')
        self.assertEqual(self.nodes['C1', '2'], 'GND')
        self.assertIn(('J3', '2'), self.nets['NSLEEP_EXT'])

    def test_native_erc_is_clean(self):
        self.assertEqual(sum(len(sheet['violations']) for sheet in self.erc['sheets']), 0)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: test_motor_reverse_disconnect_review.py NETLIST ERC_JSON')
    NETLIST, ERC = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]])
