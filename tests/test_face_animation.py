import unittest

from rig2d.face_animation import ExpressionEvent, sample_expression


class FaceAnimationTests(unittest.TestCase):
    def test_selects_neutral_outside_expression_events(self):
        event = ExpressionEvent(1.0, 2.0, "happy")
        self.assertEqual(sample_expression(0.5, (event,)), "neutral")
        self.assertEqual(sample_expression(2.0, (event,)), "neutral")

    def test_selects_active_expression(self):
        event = ExpressionEvent(1.0, 2.0, "sad")
        self.assertEqual(sample_expression(1.5, (event,)), "sad")

    def test_priority_then_latest_start_resolves_overlaps(self):
        events = (
            ExpressionEvent(0.0, 3.0, "happy", priority=1),
            ExpressionEvent(1.0, 2.0, "angry", priority=2),
            ExpressionEvent(1.2, 2.5, "sad", priority=2),
        )
        self.assertEqual(sample_expression(1.5, events), "sad")

    def test_rejects_invalid_expression_or_time(self):
        with self.assertRaises(ValueError):
            ExpressionEvent(0.0, 1.0, "unknown")
        with self.assertRaises(ValueError):
            ExpressionEvent(2.0, 1.0, "happy")
        with self.assertRaises(ValueError):
            sample_expression(-1.0)


if __name__ == "__main__":
    unittest.main()
