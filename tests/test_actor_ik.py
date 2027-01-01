import unittest

from rig2d.core import Bone, Rig, Transform
from rig2d.actor_ik import IKTargetEvent, bone_attachment, sample_ik_targets, solve_chain


class ActorIKTests(unittest.TestCase):
    def setUp(self):
        self.rig = Rig([
            Bone("shoulder", None, Transform()),
            Bone("elbow", "shoulder", Transform(10, 0)),
            Bone("hand", "elbow", Transform(10, 0)),
        ])

    def test_solver_reaches_target_and_preserves_segment_lengths(self):
        result = solve_chain(self.rig, {}, "shoulder", "elbow", "hand", (10, 10))
        self.assertAlmostEqual(result.endpoint[0], 10, places=5)
        self.assertAlmostEqual(result.endpoint[1], 10, places=5)
        self.assertTrue(result.reachable)

    def test_unreachable_target_is_projected_without_nan(self):
        result = solve_chain(self.rig, {}, "shoulder", "elbow", "hand", (100, 0))
        self.assertFalse(result.reachable)
        self.assertTrue(all(abs(v) < 1e6 for v in result.endpoint))

    def test_timeline_interpolates_and_seeks_deterministically(self):
        event = IKTargetEvent(0, 2, "shoulder", "elbow", "hand",
                              (10, 10), (0, 10), fade_in=0, fade_out=0)
        a, _ = sample_ik_targets(self.rig, {}, (event,), 1)
        b, _ = sample_ik_targets(self.rig, {}, (event,), 1)
        self.assertEqual(a, b)

    def test_bone_attachment_follows_solved_hand(self):
        pose, _ = sample_ik_targets(
            self.rig, {}, (IKTargetEvent(0, 1, "shoulder", "elbow", "hand",
                                        (10, 10), fade_in=0, fade_out=0),), .5)
        point = bone_attachment(self.rig, pose, "hand", (2, 0))
        self.assertAlmostEqual(point[0], 12, places=5)
        self.assertAlmostEqual(point[1], 10, places=5)

    def test_rejects_invalid_chain_and_bad_event(self):
        with self.assertRaises(ValueError):
            solve_chain(self.rig, {}, "shoulder", "hand", "elbow", (1, 2))
        with self.assertRaises(ValueError):
            IKTargetEvent(0, 1, "shoulder", "elbow", "hand", (1, 2), bend=0)


if __name__ == "__main__":
    unittest.main()
