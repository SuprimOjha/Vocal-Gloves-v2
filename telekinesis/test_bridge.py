import unittest
from bridge import MotionState, parse_motion_line


class ProtocolTests(unittest.TestCase):
    def test_parse_receiver_frame(self):
        frame = parse_motion_line('{"type":"motion","left":{"roll":0.8,"pitch":-3.2},"right":{"roll":12.5,"pitch":1.1}}')
        self.assertEqual(frame["left_roll"], 0.8)
        self.assertEqual(frame["left_pitch"], -3.2)
        self.assertEqual(frame["right_roll"], 12.5)
        self.assertEqual(frame["right_pitch"], 1.1)

    def test_reject_wrong_frame_type(self):
        with self.assertRaises(ValueError):
            parse_motion_line('{"type":"status"}')

    def test_reject_non_finite_angle(self):
        with self.assertRaises(ValueError):
            parse_motion_line('{"type":"motion","left":{"roll":NaN,"pitch":0},"right":{"roll":0,"pitch":0}}')

    def test_baseline_calibration(self):
        state = MotionState()
        for _ in range(20):
            state.ingest({"left_roll": 2.0, "left_pitch": -1.0, "right_roll": 4.0, "right_pitch": 3.0})
        snapshot = state.snapshot()
        self.assertTrue(snapshot["calibrated"])
        self.assertAlmostEqual(snapshot["left_roll"], 0.0)
        state.ingest({"left_roll": 5.0, "left_pitch": 1.0, "right_roll": 10.0, "right_pitch": -2.0})
        snapshot = state.snapshot()
        self.assertAlmostEqual(snapshot["left_roll"], 3.0)
        self.assertAlmostEqual(snapshot["right_roll"], 6.0)


if __name__ == "__main__":
    unittest.main()
