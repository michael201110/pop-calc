import unittest
from camera_travel_screen import screen


class TravelScreenTest(unittest.TestCase):
    def test_one_second_target(self):
        result = screen(12, .4, 2500, 1)
        self.assertAlmostEqual(result['required_rpm'], 1800)
        self.assertAlmostEqual(result['ideal_no_load_seconds'], .72)
        self.assertAlmostEqual(result['required_fraction_of_no_load'], .72)

    def test_one_and_half_second_limit(self):
        self.assertAlmostEqual(screen(12, .4, 2500, 1.5)['required_rpm'], 1200)

    def test_invalid_inputs(self):
        for values in [(0, .4, 2500, 1), (12, 0, 2500, 1), (12, .4, -1, 1), (12, .4, 2500, 0)]:
            with self.assertRaises(ValueError):
                screen(*values)


if __name__ == '__main__':
    unittest.main()
