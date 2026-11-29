import unittest
from audit_unfinished_signal_warnings import describe_endpoint


class WarningEndpointTests(unittest.TestCase):
    def test_connector_control_is_not_described_as_processor(self):
        subsystem, reason = describe_endpoint('CAM_SCL_PENDING', [('J60', '13')])
        self.assertEqual(subsystem, 'camera_control_bus')
        self.assertIn('J60 pin 13', reason)
        self.assertNotIn('processor', reason)

    def test_processor_display_endpoint(self):
        subsystem, reason = describe_endpoint('DSI_CLKP', [('U1', '37')])
        self.assertEqual(subsystem, 'display')
        self.assertIn('U1 pin 37', reason)

    def test_touch_endpoint_is_display(self):
        subsystem, reason = describe_endpoint('TOUCH_SDA_PENDING', [('J61', '2')])
        self.assertEqual(subsystem, 'display')
        self.assertIn('J61 pin 2', reason)

    def test_more_than_one_endpoint_rejected(self):
        with self.assertRaises(AssertionError):
            describe_endpoint('CTRL_SCL', [('U1', '26'), ('J60', '13')])


if __name__ == '__main__':
    unittest.main()
