"""Reject electrical/mechanical datum faults against actual exported geometry."""
import copy
import json
from pathlib import Path
import unittest
from phase27_pcb_datum import compare

OUT=Path(r'D:/popcalc-offload/phase27-pcb-mechanical-datum')


class DatumTest(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((OUT/'report.json').read_text(encoding='utf8'))
        self.pads=json.loads((OUT/'switch-pads-native.json').read_text(encoding='utf8'))

    def test_actual_196_pads(self):
        rows=compare(self.report,self.pads)
        self.assertEqual(len(rows),49)
        self.assertTrue(all(abs(r['nominal_rest_gap_using_existing_solder_study_mm']-.06)<1e-6 for r in rows))

    def test_wrong_switch_copper_side(self):
        self.pads['keys'][0]['pads'][0]['side']='B.Cu'
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_missing_switch_terminal(self):
        self.pads['keys'][0]['pads'].pop()
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_moved_pad(self):
        self.pads['keys'][0]['pads'][0]['x_mm']+=.1
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_incorrect_pad_rotation(self):
        self.pads['keys'][0]['pads'][0]['orientation_deg']=90
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_wrong_saved_axis_direction(self):
        self.report['saved_pcb_transform'][10]=1
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_missing_copper_geometry(self):
        self.report['exports'][1]['bodies']=[b for b in self.report['exports'][1]['bodies'] if b['bounds_mm'][5]<1.53]
        with self.assertRaises(AssertionError):compare(self.report,self.pads)

    def test_duplicate_copper_geometry(self):
        self.report['exports'][1]['bodies']+=copy.deepcopy(self.report['exports'][1]['bodies'])
        with self.assertRaises(AssertionError):compare(self.report,self.pads)


if __name__=='__main__':unittest.main()
