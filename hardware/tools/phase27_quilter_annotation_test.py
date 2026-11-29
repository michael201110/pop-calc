"""Regression checks for the isolated duplicate-power-reference correction."""
import copy
import unittest

import sexpdata as sx
import phase27_quilter_annotation as annotation


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        self.tree = sx.loads((annotation.BASE / 'upload-flat/storage.kicad_sch').read_text())

    def test_nine_nonphysical_refs_only(self):
        before = copy.deepcopy(self.tree)
        fixed, changes = annotation.correct(self.tree)
        self.assertEqual(self.tree, before)
        self.assertEqual(len(changes), 9)
        self.assertEqual(len({c['after'] for c in changes}), 9)
        for a, b in zip(before, fixed):
            if a != b:
                self.assertEqual(annotation.package.tag(a), 'symbol')
                props = {p[1]: p[2] for p in a if annotation.package.tag(p) == 'property'}
                self.assertEqual(props['Reference'], '#PWR01')

    def test_incomplete_correction_rejected(self):
        power = next(a for a in self.tree if annotation.package.tag(a) == 'symbol'
                     and any(annotation.package.tag(p) == 'property' and p[1:3] == ['Reference', '#PWR01'] for p in a))
        self.tree.remove(power)
        with self.assertRaises(AssertionError):
            annotation.correct(self.tree)

    def test_disagreeing_instance_ref_rejected(self):
        for symbol in self.tree:
            if annotation.package.tag(symbol) != 'symbol':
                continue
            props = {p[1]: p[2] for p in symbol if annotation.package.tag(p) == 'property'}
            if props['Reference'] == '#PWR01':
                annotation.package.one(annotation.package.one(annotation.package.one(annotation.package.one(symbol, 'instances'), 'project'), 'path'), 'reference')[1] = '#WRONG'
                break
        with self.assertRaises(AssertionError):
            annotation.correct(self.tree)


if __name__ == '__main__':
    unittest.main()
