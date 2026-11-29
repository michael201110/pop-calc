"""Actual netlist + ideal endpoint/permit tests, not motion/analog validation."""
import itertools
import unittest
from phase27_endpoint_review import P,RAIL,validate_nodes
from phase27_dual_timer_test import DualWindow
from kicad_native import sx,one,children


def logic(nodes,direction,up_clear,down_clear,driver_ok=True,power_force_ok=True):
    values={RAIL:True,'GND':False,'UP_RAW':up_clear,'DOWN_RAW':down_clear,
            'DRIVER_DIR_3V3':direction,'DRIVER_FAULT_FAST_N':driver_ok,
            'POWER_FORCE_OK_FAST_H':power_force_ok}
    # Use the exported physical pin nets, not only the requested block names.
    values[nodes['U1201','6']]=values[nodes['U1201','1']]
    values[nodes['U1201','4']]=values[nodes['U1201','3']]
    selected='1' if values[nodes['U1202','6']] else '3'
    values[nodes['U1202','4']]=values[nodes['U1202',selected]]
    return all(values[nodes['U1203',pin]] for pin in ['1','3','6'])


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree=sx.loads((P/'evidence/review.net').read_text())
        cls.nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1].removeprefix('/')
                   for net in one(tree,'nets')[1:] for n in children(net,'node')}
        cls.components={one(c,'ref')[1]:c for c in one(tree,'components')[1:]}

    def safe(self,direction,up,down,driver=True,power_force=True):
        return logic(self.nodes,direction,up,down,driver,power_force)

    def test_native_net_contract_and_NC_symbol(self):
        validate_nodes(self.nodes)
        for ref in ['SW1201','SW1202']:
            lib=one(self.components[ref],'libsource')
            self.assertEqual(one(lib,'part')[1],'SW_Push_Open')
        self.assertTrue(one(self.components['U1202'],'value')[1].startswith('74LVC1G157GW'))

    def test_all_32_direction_endpoint_fault_power_states(self):
        rows=list(itertools.product([False,True],repeat=5));self.assertEqual(len(rows),32)
        for direction,up,down,driver,power_force in rows:
            expected=(up if direction else down) and driver and power_force
            self.assertEqual(self.safe(direction,up,down,driver,power_force),expected)

    def test_each_endpoint_blocks_toward_and_allows_away(self):
        self.assertFalse(self.safe(True,False,True))
        self.assertTrue(self.safe(False,False,True))
        self.assertFalse(self.safe(False,True,False))
        self.assertTrue(self.safe(True,True,False))

    def test_both_open_or_lost_common_contact_feed_inhibits_both_directions(self):
        for direction in [False,True]:self.assertFalse(self.safe(direction,False,False))

    def test_open_return_behaves_as_affected_endpoint_not_a_diagnosed_wire_fault(self):
        self.assertFalse(self.safe(True,False,True))
        # Intentional recovery-away policy; the wire is not diagnosed healthy.
        self.assertTrue(self.safe(False,False,True))

    def test_contact_bounce_cannot_restart_held_arm_after_trip(self):
        m=DualWindow();m.event(0,arm=False,safe=self.safe(True,True,True))
        self.assertTrue(m.event(100,arm=True))
        self.assertFalse(m.event(200,safe=self.safe(True,False,True)))
        for i in range(201,220):
            self.assertFalse(m.event(i,safe=self.safe(True,bool(i%2),True)))
        self.assertFalse(m.event(220,safe=self.safe(True,True,True)))

    def test_reversing_direction_cannot_bypass_existing_fault_latch(self):
        m=DualWindow();m.event(0,arm=False,safe=self.safe(True,True,True));m.event(100,arm=True)
        self.assertFalse(m.event(200,safe=self.safe(True,False,True)))
        self.assertFalse(m.event(201,safe=self.safe(False,False,True)))
        self.assertFalse(m.event(202,arm=False))
        self.assertTrue(m.event(203,arm=True)) # Explicit recovery, remaining old timer overlap only.
        self.assertEqual(m.deadlines,[4194404,4194404])

    def test_attempted_start_into_existing_endpoint_is_inhibited(self):
        m=DualWindow();m.event(0,arm=False,safe=self.safe(True,False,True))
        self.assertFalse(m.event(100,arm=True))
        self.assertFalse(m.event(101,safe=self.safe(False,False,True)))

    def test_missing_driver_or_power_force_permit_inhibits(self):
        for direction in [False,True]:
            self.assertFalse(self.safe(direction,True,True,driver=False))
            self.assertFalse(self.safe(direction,True,True,power_force=False))

    def test_short_to_rail_at_reached_endpoint_is_a_known_unsafe_counterexample(self):
        self.assertFalse(self.safe(True,False,True)) # Real upper reached.
        self.assertTrue(self.safe(True,True,True)) # Short masks it; not covered.

    def test_injected_swap_bypass_and_bad_bias_connections_rejected(self):
        mutations=[('U1202','1','DOWN_CLEAR_H'),('U1202','3','UP_CLEAR_H'),
                   ('U1202','6',RAIL),('U1203','1',RAIL),('U1203','3',RAIL),
                   ('U1203','6',RAIL),('R1202','2',RAIL),('R1204','2',RAIL),
                   ('SW1201','1','GND'),('U1201','1','UP_CLEAR_H')]
        for ref,pin,value in mutations:
            with self.subTest(ref=ref,pin=pin):
                nodes=dict(self.nodes);nodes[ref,pin]=value
                with self.assertRaises(AssertionError):validate_nodes(nodes)
        # Independent behavioural check: swapping mux inputs reverses the
        # endpoint policy even though an unsupervised truth table might pass.
        swapped=dict(self.nodes);swapped['U1202','1']='DOWN_CLEAR_H';swapped['U1202','3']='UP_CLEAR_H'
        self.assertTrue(logic(swapped,True,False,True))


if __name__=='__main__':unittest.main(verbosity=2)
