import unittest

from camera_travel_screen import screen, symmetric_ramp_screen, linear_current_screen, stepper_rate_screen, stepper_emf_screen, nominal_sense_current


def test_pololu_linear_current_screen():
    one_second = linear_current_screen(1800, 2500, 35, 400)
    assert abs(one_second['estimated_current_ma'] - 137.2) < 0.001
    assert one_second['fraction_of_stall_current'] > 0.25
    assert linear_current_screen(2500, 2500, 35, 400)['estimated_current_ma'] == 35
    assert linear_current_screen(0, 2500, 35, 400)['estimated_current_ma'] == 400


def test_geared_stepper_average_speed_requirement():
    value = stepper_rate_screen(12, .5, 4, 20, 1)
    assert value['full_steps'] == 1920
    assert value['average_steps_per_second'] == 1920
    assert value['average_motor_rpm'] == 5760
    assert abs(stepper_emf_screen(value['average_steps_per_second'], .83)-1.5936) < 1e-9


def test_existing_driver_setting_exceeds_smaller_winding_nominal():
    assert nominal_sense_current(.15714, 1.5) > .08
    assert abs(nominal_sense_current(.12, 1.5) - .08) < 1e-12


class TravelScreenTest(unittest.TestCase):
    def test_target_and_no_load(self):
        result = screen(12, 0.4, 2500, 1)
        self.assertAlmostEqual(result['required_rpm'], 1800)
        self.assertAlmostEqual(result['ideal_no_load_seconds'], 0.72)

    def test_trapezoid_and_instantaneous(self):
        self.assertAlmostEqual(symmetric_ramp_screen(12, 0.4, 2500, 0.1)['seconds'], 0.82)
        self.assertAlmostEqual(symmetric_ramp_screen(12, 0.4, 2500, 0)['seconds'], 0.72)

    def test_short_stroke_is_triangular(self):
        result = symmetric_ramp_screen(0.1, 0.4, 2500, 0.1)
        self.assertEqual(result['profile'], 'triangular')
        self.assertLess(result['peak_rpm'], 2500)

    def test_invalid_values(self):
        for args in [(0, 0.4, 2500, 0.1), (12, 0, 2500, 0.1),
                     (12, 0.4, 0, 0.1), (12, 0.4, 2500, -1)]:
            with self.assertRaises(ValueError):
                symmetric_ramp_screen(*args)


if __name__ == '__main__':
    unittest.main()
