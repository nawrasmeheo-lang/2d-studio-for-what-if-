import unittest

from rig2d.animation import Clip
from rig2d.camera2d import sample_camera
from rig2d.core import Transform
from rig2d.easing import apply_easing
from rig2d.scene_schema import CameraKey


class EasingQualityTests(unittest.TestCase):
    def test_linear_preserves_fraction(self):
        self.assertAlmostEqual(apply_easing(0.25, "linear"), 0.25)

    def test_smoothstep_has_zero_endpoint_velocity(self):
        self.assertEqual(apply_easing(0.0, "smoothstep"), 0.0)
        self.assertEqual(apply_easing(1.0, "smoothstep"), 1.0)
        self.assertAlmostEqual(apply_easing(1e-5, "smoothstep"), 0.0, places=8)
        self.assertAlmostEqual(apply_easing(1.0 - 1e-5, "smoothstep"), 1.0, places=8)

    def test_smootherstep_is_symmetric_and_monotonic(self):
        values = [apply_easing(i / 20, "smootherstep") for i in range(21)]
        self.assertEqual(values[0], 0.0)
        self.assertEqual(values[-1], 1.0)
        self.assertTrue(all(a <= b for a, b in zip(values, values[1:])))
        for i in range(21):
            self.assertAlmostEqual(values[i] + values[20 - i], 1.0)

    def test_ease_in_out_and_out_have_expected_bias(self):
        self.assertLess(apply_easing(0.25, "ease_in"), 0.25)
        self.assertGreater(apply_easing(0.25, "ease_out"), 0.25)
        self.assertAlmostEqual(apply_easing(0.25, "ease_in_out"),
                               1.0 - apply_easing(0.75, "ease_in_out"))

    def test_clamps_progress_and_rejects_invalid_inputs(self):
        self.assertEqual(apply_easing(-2.0, "linear"), 0.0)
        self.assertEqual(apply_easing(2.0, "linear"), 1.0)
        with self.assertRaises(ValueError):
            apply_easing(float("nan"), "linear")
        with self.assertRaises(ValueError):
            apply_easing(0.5, "unknown")

    def test_animation_clip_uses_selected_easing(self):
        keys = {"root": [(0.0, Transform()), (1.0, Transform(x=100.0))]}
        linear = Clip(keys, 1.0, easing="linear").sample(0.25)["root"]
        eased = Clip(keys, 1.0, easing="ease_in").sample(0.25)["root"]
        self.assertAlmostEqual(linear.x, 25.0)
        self.assertAlmostEqual(eased.x, 6.25)

    def test_camera_uses_selected_easing_and_keeps_default_compatible(self):
        keys = [CameraKey(0.0, (0.0, 0.0)), CameraKey(1.0, (100.0, 50.0), 2.0)]
        default = sample_camera(keys, 0.25, (0.0, 0.0))
        linear = sample_camera(keys, 0.25, (0.0, 0.0), easing="linear")
        self.assertAlmostEqual(linear.center[0], 25.0)
        self.assertAlmostEqual(default.center[0], 15.625)
        self.assertAlmostEqual(linear.zoom, 1.25)

    def test_invalid_clip_easing_is_rejected_at_construction(self):
        with self.assertRaises(ValueError):
            Clip({}, 1.0, easing="springy-not-supported")


if __name__ == "__main__":
    unittest.main()
