"""Independent analytic boundary cases for the read-only land diagnostic."""
import math
import unittest
from phase27_usb_clearance import circle_to_roundrect as gap


class GeometryTests(unittest.TestCase):
    def test_axial_rectangle(self):
        self.assertAlmostEqual(gap((0, 3), .5, (0, 0), (2, 2), 0), 1.5)

    def test_diagonal_rectangle(self):
        self.assertAlmostEqual(gap((3, 3), .5, (0, 0), (2, 2), 0), math.sqrt(8)-.5)

    def test_tangent(self):
        self.assertAlmostEqual(gap((0, 1.5), .5, (0, 0), (2, 2), .25), 0)

    def test_overlap(self):
        self.assertLess(gap((0, 1.4), .5, (0, 0), (2, 2), .25), 0)

    def test_circle_limit(self):
        self.assertAlmostEqual(gap((3, 4), .5, (0, 0), (2, 2), 1), 3.5)

    def test_translation_and_reflection(self):
        value = gap((2.89, -2.605), .325, (3.2, -3.68), (.6, 1.15), .15)
        self.assertAlmostEqual(value, gap((-2.89, -2.605), .325, (-3.2, -3.68), (.6, 1.15), .15))
        self.assertAlmostEqual(value, gap((102.89, 97.395), .325, (103.2, 96.32), (.6, 1.15), .15))

    def test_invalid_radius(self):
        with self.assertRaises(AssertionError):
            gap((3, 4), .5, (0, 0), (2, 2), 1.1)


if __name__ == '__main__':
    unittest.main()
