import unittest

from rig2d.animation_quality import analyze_pose_sequence
from rig2d.core import Bone, Rig, Transform
from rig2d.secondary import FootLock


class AnimationQualityReportTests(unittest.TestCase):
    def setUp(self):
        self.rig = Rig([
            Bone("root", None, Transform()),
            Bone("torso", "root", Transform(0, 10)),
            Bone("left_foot", "root", Transform(-5, 20)),
            Bone("right_foot", "root", Transform(5, 20)),
        ])

    def test_reports_clean_static_sequence(self):
        frames = [
            {"time": 0.0, "pose": {}, "contacts": {}},
            {"time": 1.0, "pose": {}, "contacts": {}},
        ]
        report = analyze_pose_sequence(self.rig, frames, fps=24)
        self.assertTrue(report["ok"])
        self.assertEqual(report["frame_count"], 2)
        self.assertEqual(report["metrics"]["max_planted_foot_speed"], 0.0)
        self.assertEqual(report["issues"], [])

    def test_detects_planted_foot_sliding_in_world_space(self):
        frames = [
            {"time": 0.0, "pose": {}, "contacts": {"left_foot": FootLock((-5, 20), True)}},
            {"time": 0.5, "pose": {"root": Transform(x=20)}, "contacts": {"left_foot": FootLock((-5, 20), True)}},
        ]
        report = analyze_pose_sequence(self.rig, frames, fps=24, max_foot_slide=10)
        self.assertFalse(report["ok"])
        self.assertGreater(report["metrics"]["max_planted_foot_speed"], 10)
        self.assertEqual(report["issues"][0]["code"], "foot_slide")

    def test_reports_bone_stretch_and_can_warn_without_failing(self):
        frames = [
            {"time": 0.0, "pose": {}, "contacts": {}},
            {"time": 1.0, "pose": {"root": Transform(sx=1.2)}, "contacts": {}},
        ]
        report = analyze_pose_sequence(
            self.rig, frames, fps=24, max_bone_length_error=0.05
        )
        self.assertFalse(report["ok"])
        self.assertTrue(any(issue["code"] == "bone_length_drift"
                            for issue in report["issues"]))

    def test_rejects_malformed_pose_values_and_contacts(self):
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [
                {"time": 0.0, "pose": {"root": "not-a-transform"}}
            ])
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [
                {"time": 0.0, "pose": {}, "contacts": {"head": FootLock()}}
            ])
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [{"time": float("inf"), "pose": {}}])

    def test_rejects_non_monotonic_or_invalid_samples(self):
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [
                {"time": 1.0, "pose": {}}, {"time": 1.0, "pose": {}}
            ], fps=24)
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [], fps=0)
        with self.assertRaises(ValueError):
            analyze_pose_sequence(self.rig, [], fps="24")


if __name__ == "__main__":
    unittest.main()
