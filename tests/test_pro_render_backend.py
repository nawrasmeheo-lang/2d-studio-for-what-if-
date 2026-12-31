import unittest

from rig2d.pro_render_backend import backend_status, render_primitives
from rig2d.specialized_renderer import SpecializedRenderEngine


class ProRenderBackendStatusTests(unittest.TestCase):
    def test_backend_status_is_explicit_about_active_render_path(self):
        status = backend_status()
        self.assertIn(status["backend"], {"cpu-fallback", "windows-d2d-d3d11"})
        self.assertEqual(status["scene_frame_path"], "python-cpu")
        self.assertIsInstance(status["hardware_available"], bool)
        self.assertIsInstance(status["native_module_loaded"], bool)
        self.assertIsInstance(status["native_primitives_available"], bool)
        self.assertTrue(status["detail"])

    def test_primitive_rendering_returns_rgba_frame(self):
        frame = render_primitives(24, 16, [
            {"type": "rect", "x": 1, "y": 2, "width": 8, "height": 6,
             "color": (255, 0, 0, 255)},
            {"type": "ellipse", "x": 12, "y": 2, "width": 8, "height": 8,
             "color": (0, 255, 0, 255)},
        ])
        self.assertEqual(frame.mode, "RGBA")
        self.assertEqual(frame.size, (24, 16))
        self.assertEqual(frame.getpixel((4, 4)), (255, 0, 0, 255))
        self.assertEqual(frame.getpixel((16, 6)), (0, 255, 0, 255))

    def test_primitive_input_validation(self):
        with self.assertRaises(ValueError):
            render_primitives(0, 10, [])
        with self.assertRaises(ValueError):
            render_primitives(10, 10, [{"type": "unknown"}])
        with self.assertRaises(ValueError):
            render_primitives(10, 10, [
                {"type": "rect", "width": -1, "height": 2}
            ])

    def test_engine_exposes_primitive_rendering_and_metrics(self):
        engine = SpecializedRenderEngine()
        frame = engine.render_primitives(
            (12, 12),
            [{"type": "rect", "x": 0, "y": 0, "width": 5, "height": 5}],
        )
        self.assertEqual(frame.size, (12, 12))
        self.assertEqual(engine.report()["primitive_frames_rendered"], 1)


if __name__ == "__main__":
    unittest.main()
