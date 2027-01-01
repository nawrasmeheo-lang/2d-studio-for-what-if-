import tempfile
import unittest
from pathlib import Path

from PIL import Image
from rig2d.environment import Environment, EnvironmentProp, Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.camera2d import CameraState
from rig2d.environment_camera_render import render_camera
from rig2d.frame_pipeline import FramePipeline, FramePlan
from rig2d.prop_system import PropEvent


class EnvironmentPropRenderTests(unittest.TestCase):
    def _setup(self, folder):
        root = Path(folder)
        Image.new("RGBA", (100, 100), (20, 30, 40, 255)).save(root / "bg.png")
        Image.new("RGBA", (20, 10), (255, 0, 0, 255)).save(root / "sword.png")
        prop = EnvironmentProp("sword", "Sword", "weapons_tools", "sword.png",
                               (50, 50), (20, 10), depth=1.0, interaction="pickup")
        env = Environment((100, 100), (Layer("bg.png"),), {}, (prop,))
        return EnvironmentRenderer(root), env

    def test_prop_is_rendered_at_world_position_and_camera_zoom(self):
        with tempfile.TemporaryDirectory() as folder:
            renderer, env = self._setup(folder)
            image = render_camera(renderer, env, CameraState((50, 50), 1.0), (100, 100))
            self.assertEqual(image.getpixel((50, 50)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((10, 10)), (20, 30, 40, 255))

    def test_prop_event_moves_and_hides_sprite(self):
        with tempfile.TemporaryDirectory() as folder:
            renderer, env = self._setup(folder)
            pipeline = FramePipeline(renderer, env)
            moved = FramePlan(prop_events=(PropEvent(0, 1, "sword", "move", position=(80, 50)),))
            image = pipeline.render(CameraState((50, 50), 1.0), (100, 100), 1, plan=moved)
            self.assertEqual(image.getpixel((80, 50)), (255, 0, 0, 255))
            hidden = FramePlan(prop_events=(PropEvent(0, 0, "sword", "hide"),))
            image = pipeline.render(CameraState((50, 50), 1.0), (100, 100), 1, plan=hidden)
            self.assertEqual(image.getpixel((50, 50)), (20, 30, 40, 255))

    def test_prop_rotation_and_alpha_are_applied(self):
        with tempfile.TemporaryDirectory() as folder:
            renderer, env = self._setup(folder)
            from rig2d.prop_system import PropPose
            pose = PropPose("sword", "sword.png", (50, 50), 90, 2, 0.5, True, "default")
            image = render_camera(renderer, env, CameraState((50, 50), 1.0),
                                  (100, 100), prop_poses=(pose,))
            self.assertEqual(image.getpixel((50, 50)), (138, 15, 20, 255))

    def test_partially_offscreen_prop_is_clipped_without_render_error(self):
        with tempfile.TemporaryDirectory() as folder:
            renderer, env = self._setup(folder)
            from rig2d.prop_system import PropPose
            pose = PropPose("sword", "sword.png", (-5, 50), 0, 1, 1, True, None)
            image = render_camera(renderer, env, CameraState((50, 50), 1.0),
                                  (100, 100), prop_poses=(pose,))
            self.assertEqual(image.getpixel((0, 50)), (255, 0, 0, 255))
            self.assertEqual(image.getpixel((30, 50)), (20, 30, 40, 255))

    def test_prop_depth_is_interleaved_with_environment_layers(self):
        with tempfile.TemporaryDirectory() as folder:
            renderer, env = self._setup(folder)
            Image.new("RGBA", (100, 100), (0, 255, 0, 255)).save(Path(folder) / "foreground.png")
            layered = Environment(
                (100, 100), (Layer("bg.png", 0.5), Layer("foreground.png", 2.0)),
                {}, env.props,
            )
            image = render_camera(renderer, layered, CameraState((50, 50), 1.0), (100, 100))
            self.assertEqual(image.getpixel((50, 50)), (0, 255, 0, 255))


if __name__ == "__main__":
    unittest.main()
