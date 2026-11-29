"""Check TPS61085 review sheet connectivity and its documented first-pass screens."""
import sys
import unittest
from pathlib import Path
import sexpdata as sx

from phase27_complete_endpoints import netlist_semantics
from phase27_sch_common import kids, one


class TPS61085ReviewTests(unittest.TestCase):
    def test_ti_pin_map_and_power_stage_connectivity(self):
        comps, nets = netlist_semantics(NETLIST)
        self.assertEqual(comps['U1'][0], 'TPS61085DGK')
        self.assertEqual(comps['U1'][1], 'ReviewFootprints:TPS61085_DGK_TI_Land')
        # TI TPS61085 DGK top-view pinout: 1=COMP, 2=FB, 3=EN, 4=PGND,
        # 5=SW, 6=IN, 7=FREQ, 8=SS (TI datasheet SLVS859 Rev. B, §6).
        tree = sx.loads(NETLIST.read_text(encoding='utf8'))
        functions = {}
        for net in kids(one(tree, 'nets'), 'net'):
            for node in kids(net, 'node'):
                if str(one(node, 'ref')[1]) == 'U1':
                    functions[str(one(node, 'pin')[1])] = str(one(node, 'pinfunction')[1])
        self.assertEqual(functions, {
            '1': 'COMP_1', '2': 'FB_2', '3': 'EN_3', '4': 'GND_4',
            '5': 'SW_5', '6': 'VIN_6', '7': 'FREQ_7', '8': 'SS_8',
        })
        self.assertEqual(nets['/BST_EN'], {('U1', '3'), ('J3', '1'), ('R4', '1')})
        self.assertEqual(nets['/FB'], {('U1', '2'), ('R1', '2'), ('R2', '1')})
        self.assertEqual(nets['/COMP'], {('U1', '1'), ('R3', '1')})
        self.assertTrue({('U1', '4'), ('U1', '7'), ('C4', '2')} <= nets['/GND'])
        self.assertEqual(nets['/VIN'], {('U1', '6'), ('L1', '1'), ('C1', '1'), ('C2', '1'), ('C3', '1'), ('J1', '1'), ('FL1', '1')})
        # PMEG2020EJ and the KiCad symbol both identify pad 1 as cathode.
        self.assertEqual(nets['/SW'], {('U1', '5'), ('L1', '2'), ('D1', '2')})
        self.assertEqual(nets['/VOUT_6V'], {('D1', '1'), ('J2', '1'), ('R1', '1'), ('FL2', '1'),
                                             ('C5', '1'), ('C6', '1'), ('C7', '1'), ('C8', '1')})
        self.assertIn(('U1', '8'), nets['/SS'])
        self.assertIn(('U1', '7'), nets['/GND'])  # FREQ low selects 650 kHz.
        self.assertIn(('R2', '2'), nets['/GND'])
        self.assertEqual(comps['L1'][0], '6.8uH Coilcraft XAL6060-682MEC; Isat 9.2A typ (30% drop), Irms 7A (40C rise)')
        self.assertEqual(comps['D1'][0], 'PMEG2020EJ; 20V, IF 2A, IFRM 7A')

    def test_diode_pin_functions_match_actual_export(self):
        # A net-number check alone would miss a future symbol with K/A swapped.
        tree = sx.loads(NETLIST.read_text(encoding='utf8'))
        functions = {}
        for net in kids(one(tree, 'nets'), 'net'):
            for node in kids(net, 'node'):
                if str(one(node, 'ref')[1]) == 'D1':
                    functions[str(one(node, 'pin')[1])] = str(one(node, 'pinfunction')[1])
        self.assertEqual(functions, {'1': 'K_1', '2': 'A_2'})

    def test_output_current_ripple_and_comp_screens(self):
        comps, nets = netlist_semantics(NETLIST)
        vin, vout, iout, eta = 2.85, 6.0, 0.4, 0.80
        lnom, ltolerance, fs_min = 6.8e-6, 0.20, 480e3
        co = 44e-6  # Explicit assumed effective capacitance, not verified from bias curves.
        duty = 1 - vin * eta / vout
        il_avg = vout * iout / (vin * eta)
        ripple = vin * duty / (lnom * (1-ltolerance) * fs_min)
        peak = il_avg + ripple / 2
        iout_max = (2.0 - ripple/2) * vin/vout * eta
        rcomp = 110 * vin * vout * co / (lnom * iout)
        ccomp = vout * co / (7.5 * iout * rcomp)
        self.assertAlmostEqual(il_avg, 1.0526, places=3)
        self.assertAlmostEqual(ripple, 0.677, places=3)
        self.assertAlmostEqual(peak, 1.391, places=3)
        self.assertAlmostEqual(iout_max, 0.631, places=3)
        self.assertGreater(iout_max, iout)
        self.assertAlmostEqual(rcomp, 30.43e3, delta=50)
        self.assertAlmostEqual(ccomp, 2.89e-9, delta=0.02e-9)
        self.assertLess(30.1e3, 120e3)
        self.assertGreater(2.7e-9, 820e-12)
        self.assertAlmostEqual(1.238*(1+69.1/18.0), 5.991, places=3)
        self.assertAlmostEqual(1.238/18.0*1e3, 68.78, places=1)
        # Independent resistor/reference corners, excluding line/load/transients.
        # Pololu specifies 3–6 V nominal; the high corner can exceed 6 V.
        vout_min = 1.230 * (1 + 69.1 * .99 / (18.0 * 1.01))
        vout_max = 1.246 * (1 + 69.1 * 1.01 / (18.0 * .99))
        self.assertAlmostEqual(vout_min, 5.858, places=3)
        self.assertAlmostEqual(vout_max, 6.126, places=3)
        self.assertGreater(vout_max, 6.0)
        self.assertEqual(comps['R3'][0], '30.1k 1% COMP resistor; first-pass TI Eq. 9')
        self.assertEqual(comps['C9'][0], '2.7nF 10% COMP capacitor; first-pass TI Eq. 9')
        self.assertIn(('R3', '2'), nets['/COMP_Z'])
        self.assertIn(('C9', '1'), nets['/COMP_Z'])


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python test_tps61085_motor_boost_review.py EXPORTED_NETLIST')
    NETLIST = Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0]])
