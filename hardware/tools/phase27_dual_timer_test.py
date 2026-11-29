"""Ideal discrete-event dual-window checks, including known unsafe cases.

No analog timing, edge propagation, metastability, rail fault, force or hardware
qualification. An unsafe counterexample passing its regression is NOT safety.
"""
import math
import unittest
from phase27_dual_timer_review import P, RAIL, validate_nodes, timing
from kicad_native import sx, one, children


class DualWindow:
    def __init__(self,durations=(4194304,4194304)):
        self.durations=durations;self.arm=False;self.safe=False;self.q=False;self.now=0
        self.windows=[False,False];self.deadlines=[None,None];self.rset_open=[False,False]
        self.stuck_low=[False,False];self.gate_stuck_high=False

    def combined(self):
        return self.gate_stuck_high or all(w and not low for w,low in zip(self.windows,self.stuck_low))

    def settle(self,fall=False):
        if not self.safe:self.q=False
        elif not self.arm:self.q=True
        elif fall:self.q=False

    def event(self,now,arm=None,safe=None):
        if now<self.now:raise ValueError('nonmonotonic model time')
        self.now=now;old=self.combined()
        for i in range(2):
            if self.windows[i] and self.deadlines[i] is not None and now>=self.deadlines[i]:self.windows[i]=False
        self.settle(old and not self.combined())
        old_arm=self.arm
        if safe is not None:self.safe=safe
        if arm is not None:self.arm=arm
        if self.arm and not old_arm:
            for i in range(2):
                if not self.windows[i]:
                    self.windows[i]=True
                    self.deadlines[i]=None if self.rset_open[i] else now+self.durations[i]
        self.settle()
        return self.arm and self.q and self.combined()

    def break_rset(self,index):
        self.rset_open[index]=True;self.deadlines[index]=None


class DualTimerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree=sx.loads((P/'evidence/review.net').read_text())
        cls.nodes={(one(n,'ref')[1],str(one(n,'pin')[1])):one(net,'name')[1].removeprefix('/')
                   for net in one(tree,'nets')[1:] for n in children(net,'node')}
        cls.components={one(c,'ref')[1]:c for c in one(tree,'components')[1:]}

    def start(self,durations=(1000,1500)):
        m=DualWindow(durations);self.assertFalse(m.event(0,arm=False,safe=True))
        self.assertTrue(m.event(100,arm=True));return m

    def test_actual_exported_pin_contract_and_exact_timer_variants(self):
        validate_nodes(self.nodes)
        for ref in ['U1001','U1006']:
            self.assertTrue(one(self.components[ref],'value')[1].startswith('LTC6993IS6-1#TRMPBF'))
        # TI DBV physical pin order, independently explicit here.
        self.assertEqual([self.nodes['U1007',str(i)] for i in range(1,6)],
                         ['WINDOW_A_H','WINDOW_B_H','GND','WINDOW_H',RAIL])
        self.assertTrue(one(self.components['R1007'],'value')[1].startswith('100k 1%'))

    def test_healthy_first_expiry_latches_until_disarm(self):
        m=self.start();self.assertTrue(m.event(1099));self.assertFalse(m.event(1100))
        self.assertFalse(m.event(2000000));self.assertFalse(m.q)

    def test_each_single_open_rset_during_pulse_is_bounded_by_other(self):
        for fault in range(2):
            with self.subTest(open_rset=fault):
                m=self.start();m.break_rset(fault);end=m.deadlines[1-fault]
                self.assertTrue(m.event(end-1));self.assertFalse(m.event(end))
                self.assertFalse(m.event(1000000000));self.assertFalse(m.q)

    def test_each_rset_open_before_trigger_is_still_bounded(self):
        for fault in range(2):
            m=DualWindow((1000,1500));m.break_rset(fault)
            m.event(0,safe=True,arm=False);self.assertTrue(m.event(100,arm=True))
            self.assertFalse(m.event(m.deadlines[1-fault]))

    def test_either_window_stuck_low_inhibits(self):
        for fault in range(2):
            m=DualWindow();m.stuck_low[fault]=True;m.event(0,safe=True,arm=False)
            self.assertFalse(m.event(100,arm=True));self.assertFalse(m.event(100000000))

    def test_safety_fault_clear_cannot_restart_held_arm(self):
        m=self.start();self.assertFalse(m.event(101,safe=False))
        self.assertFalse(m.event(102,safe=True));self.assertFalse(m.event(500))

    def test_cancel_does_not_clear_active_timer_or_give_fresh_early_budget(self):
        m=self.start();ends=list(m.deadlines);self.assertFalse(m.event(200,arm=False))
        self.assertTrue(all(m.windows));self.assertTrue(m.event(300,arm=True))
        self.assertEqual(m.deadlines,ends);self.assertFalse(m.event(1100))

    def test_rapid_retriggers_do_not_extend_existing_overlap(self):
        m=self.start((1000000,1500000));ends=list(m.deadlines)
        for i in range(1,1000):
            self.assertFalse(m.event(100+i*500,arm=False))
            self.assertTrue(m.event(101+i*500,arm=True));self.assertEqual(m.deadlines,ends)
        self.assertFalse(m.event(1000100))

    def test_full_new_budget_only_after_both_expired_and_explicit_rearm(self):
        m=self.start();m.event(1600);m.event(1700,arm=False)
        self.assertTrue(m.event(1800,arm=True));self.assertEqual(m.deadlines,[2800,3300])

    def test_full_temperature_initial_tolerance_screen_one_failed_timer(self):
        t=timing()
        for fault in range(2):
            for duration in [math.floor(t['screened_min_s']*1e6),math.ceil(t['screened_max_s']*1e6)]:
                m=self.start((duration,duration));m.break_rset(fault)
                self.assertFalse(m.event(m.deadlines[1-fault]+1))

    def test_both_open_rsets_remain_an_unsafe_counterexample(self):
        m=self.start();m.break_rset(0);m.break_rset(1)
        self.assertTrue(m.event(1000000000)) # Known failure; not safety qualification.
        self.assertFalse(m.event(1000000001,safe=False))

    def test_shared_combining_gate_stuck_high_remains_unsafe(self):
        m=DualWindow((1000,1500));m.gate_stuck_high=True
        m.event(0,arm=False,safe=True);self.assertTrue(m.event(100,arm=True))
        self.assertTrue(m.event(1000000000)) # Windows expire but gate defeats both.

    def test_shared_timing_and_gate_bypass_wiring_mutations_rejected(self):
        mutations=[('U1006','3','TIMER_A_SET'),('U1006','4','TIMER_A_DIV'),
                   ('U1007','1',RAIL),('U1007','2',RAIL),('U1007','4','WINDOW_A_H'),
                   ('U1005','6','WINDOW_A_H'),('U1004','1','WINDOW_B_H'),
                   ('U1002','6',RAIL),('R1007','2',RAIL),('U1006','1',RAIL)]
        for ref,pin,value in mutations:
            with self.subTest(ref=ref,pin=pin):
                nodes=dict(self.nodes);nodes[ref,pin]=value
                with self.assertRaises(AssertionError):validate_nodes(nodes)


if __name__=='__main__':unittest.main(verbosity=2)
