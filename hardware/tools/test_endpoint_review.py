"""Regression checks for the endpoint review's netlist reader and merge gate."""
from pathlib import Path
import tempfile
import unittest

import phase27_complete_endpoints as endpoints


class EndpointReviewTests(unittest.TestCase):
    def test_real_kicad_comp_tag_is_not_silently_skipped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.net'
            path.write_text('''(export (components
                (comp (ref R1) (value "10k") (footprint "Resistor_SMD:R_0603_1608Metric")))
                (nets (net (code 1) (name "GND") (node (ref R1) (pin "2")))))''', encoding='utf8')
            components, nets = endpoints.netlist_semantics(path)
            self.assertEqual(components, {'R1': ('10k', 'Resistor_SMD:R_0603_1608Metric')})
            self.assertEqual(nets, {'GND': frozenset({('R1', '2')})})

    def test_empty_inventory_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'test.net'
            path.write_text('(export (components) (nets))', encoding='utf8')
            with self.assertRaisesRegex(AssertionError, 'empty component inventory'):
                endpoints.netlist_semantics(path)

    def test_unqualified_draft_cannot_be_promoted(self):
        with self.assertRaisesRegex(RuntimeError, 'Production promotion is blocked'):
            endpoints.main(stage_only=False)


if __name__ == '__main__':
    unittest.main()
