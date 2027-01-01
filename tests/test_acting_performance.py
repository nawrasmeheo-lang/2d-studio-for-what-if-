import unittest

from rig2d.core import Bone, Rig, Transform
from rig2d.motion_controller import MotionController
from rig2d.face_animation import ExpressionEvent
from rig2d.motion_controller import MotionEvent
from rig2d.actor_ik import IKTargetEvent
from rig2d.acting_performance import sample_performance


class ActingPerformanceTests(unittest.TestCase):
    def setUp(self):
        self.rig = Rig([
            Bone("root", None, Transform()),
            Bone("upper", "root", Transform(10, 0)),
            Bone("hand", "upper", Transform(10, 0)),
        ])
        self.controller = MotionController(self.rig)

    def test_composes_motion_expression_viseme_and_attachment(self):
        sample = sample_performance(
            self.rig, self.controller, .5,
            motion_events=(MotionEvent(0, 1, "talk"),),
            face_events=(ExpressionEvent(0, 1, "happy"),),
            phonemes=({"start": 0, "end": 1, "shape": "AA"},),
            attachment_points={"prop": ("hand", (1, 0))},
        )
        self.assertEqual(sample.expression, "happy")
        self.assertEqual(sample.viseme, "AA")
        self.assertEqual(sample.attachments["prop"], (21.0, 0.0))

    def test_ik_is_composed_before_attachment_resolution(self):
        sample = sample_performance(
            self.rig, self.controller, .5,
            ik_events=(IKTargetEvent(0, 1, "root", "upper", "hand",
                                     (10, 10), fade_in=0, fade_out=0),),
            attachment_points={"held": ("hand", (0, 0))},
        )
        self.assertAlmostEqual(sample.attachments["held"][0], 10, places=5)
        self.assertAlmostEqual(sample.attachments["held"][1], 10, places=5)

    def test_random_access_does_not_change_sample(self):
        first = sample_performance(self.rig, self.controller, .4)
        sample_performance(self.rig, self.controller, .9)
        again = sample_performance(self.rig, self.controller, .4)
        self.assertEqual(first, again)

    def test_rejects_unknown_viseme(self):
        with self.assertRaises(ValueError):
            sample_performance(self.rig, self.controller, .2,
                               phonemes=({"start": 0, "end": 1, "shape": "INVALID"},))


if __name__ == "__main__":
    unittest.main()
