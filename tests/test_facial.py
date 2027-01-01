import unittest

from rig2d.core import Transform
from rig2d.facial import blink_amount, facial_pose


class FacialActingTests(unittest.TestCase):
    def setUp(self):
        self.base = {
            "left_eye": Transform(),
            "right_eye": Transform(),
            "left_brow": Transform(),
            "right_brow": Transform(),
            "mouth": Transform(),
            "jaw": Transform(),
        }

    def test_expression_channels_are_distinct_and_non_mutating(self):
        happy = facial_pose(self.base, .5, "happy")
        angry = facial_pose(self.base, .5, "angry")
        self.assertGreater(happy["mouth"].sx, angry["mouth"].sx)
        self.assertNotEqual(happy["left_brow"].rotation,
                            angry["left_brow"].rotation)
        self.assertEqual(self.base["mouth"], Transform())

    def test_gaze_is_clamped_and_applied_to_both_eyes(self):
        pose = facial_pose(self.base, .5, gaze=(4., -3.))
        self.assertEqual(pose["left_eye"].x, .25)
        self.assertEqual(pose["right_eye"].y, -.25)

    def test_blink_is_smooth_and_closes_both_eyes(self):
        self.assertEqual(blink_amount(.0, (0.,)), 0.)
        self.assertAlmostEqual(blink_amount(.06, (0.,)), 1.)
        pose = facial_pose(self.base, .06, blink_times=(0.,))
        self.assertLess(pose["left_eye"].sy, .1)
        self.assertEqual(pose["left_eye"].sy, pose["right_eye"].sy)

    def test_blink_schedule_is_deterministic_and_non_overwriting(self):
        self.assertEqual(blink_amount(.2, (0., .2)), 0.)
        self.assertEqual(facial_pose(self.base, .4, "neutral"),
                         facial_pose(self.base, .4, "neutral"))

    def test_optional_bones_and_intensity_zero(self):
        self.assertEqual(facial_pose({"torso": Transform()}, .2),
                         {"torso": Transform()})
        self.assertEqual(facial_pose(self.base, .2, "surprised", 0.), self.base)

    def test_invalid_expression_and_values_are_rejected(self):
        for kwargs in ({"expression": "mystery"},
                       {"intensity": 1.1}, {"gaze": (float("nan"), 0.)},
                       {"blink_duration": 0.}):
            with self.assertRaises(ValueError):
                facial_pose(self.base, .2, **kwargs)


if __name__ == "__main__":
    unittest.main()
