import unittest
from PIL import Image
from rig2d.specialized_renderer import RenderProfile, SpecializedRenderEngine


class FakeSession:
    def __init__(self):
        self.calls = []
        self.resets = 0

    def reset(self):
        self.resets += 1

    def frame(self, time, camera, viewport, plan, quality, safe, background):
        self.calls.append((time, quality, safe))
        return Image.new("RGBA", viewport, (20, 40, 60, 255))


class ProRenderTests(unittest.TestCase):
    def test_default_profile_uses_maximum_quality(self):
        self.assertEqual(RenderProfile().quality, 4)
        self.assertEqual(SpecializedRenderEngine().report()["profile"]["quality"], 4)

    def test_render_one_frame_and_report(self):
        engine = SpecializedRenderEngine()
        session = FakeSession()
        frame = engine.render_frame(session, 0.5, object(), (32, 24))
        self.assertEqual(frame.mode, "RGBA")
        self.assertEqual(frame.size, (32, 24))
        report = engine.report()
        self.assertEqual(report["frames_rendered"], 1)
        self.assertEqual(report["engine"], "whatif.pro-render")

    def test_streams_frames_and_resets_session(self):
        engine = SpecializedRenderEngine()
        session = FakeSession()
        frames = list(engine.iter_frames(
            session, 1.0, 4, lambda t: object(), (16, 16)))
        self.assertEqual(len(frames), 4)
        self.assertEqual(session.resets, 1)
        self.assertEqual([x[0] for x in session.calls], [0, .25, .5, .75])
        self.assertTrue(all(frame.mode == "RGB" for frame in frames))

    def test_rejects_pixel_budget_overflow(self):
        engine = SpecializedRenderEngine(RenderProfile(max_pixels=100))
        with self.assertRaisesRegex(ValueError, "pixel budget"):
            engine.render_frame(FakeSession(), 0, object(), (11, 10))

    def test_rejects_frame_budget_overflow_before_rendering(self):
        engine = SpecializedRenderEngine(RenderProfile(max_frames=10))
        with self.assertRaisesRegex(ValueError, "frame budget"):
            list(engine.iter_frames(
                FakeSession(), 2.0, 10, lambda t: object(), (16, 16)))

    def test_rejects_bad_profile(self):
        with self.assertRaises(ValueError):
            RenderProfile(quality=0)
        with self.assertRaises(ValueError):
            RenderProfile(max_fps=121)


    def test_addon_discovery_publishes_engine_factory(self):
        from pathlib import Path
        from rig2d.addon_discovery import install
        from rig2d.addon_runtime import Runtime
        root = Path(__file__).resolve().parents[1] / "addons"
        runtime = Runtime()
        install(runtime, root)
        runtime.enable("pro-render")
        factory = runtime.registry.resolve("render.engine.create").handler
        engine = factory()
        self.assertIsInstance(engine, SpecializedRenderEngine)
        runtime.disable("pro-render")


if __name__ == "__main__":
    unittest.main()
