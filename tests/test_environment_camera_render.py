import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.camera2d import CameraState
from rig2d.environment import Environment, Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.environment_camera_render import render_camera

class CameraRenderTests(unittest.TestCase):
    def test_identity_matches_existing_renderer(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA", (16, 12), (20, 40, 60, 255)).save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((16,12),(Layer("a.png"),))
            self.assertEqual(render_camera(r,e,CameraState((8,6)),(16,12)).tobytes(),
                             r.render(e).tobytes())
    def test_zoom_keeps_center(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new("RGBA",(20,20),(0,0,0,0))
            im.putpixel((10,10),(255,0,0,255))
            im.save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((20,20),(Layer("a.png"),))
            out=render_camera(r,e,CameraState((10,10),2),(20,20),
                              resample=Image.Resampling.NEAREST)
            self.assertEqual(out.getpixel((10,10)),(255,0,0,255))
            self.assertEqual(out.getpixel((11,11)),(255,0,0,255))
    def test_full_depth_translation(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new("RGBA",(20,10),(0,0,0,0))
            im.putpixel((12,5),(255,0,0,255))
            im.save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((20,10),(Layer("a.png",1),))
            out=render_camera(r,e,CameraState((12,5)),(20,10),
                              resample=Image.Resampling.NEAREST)
            self.assertEqual(out.getpixel((10,5)),(255,0,0,255))
    def test_invalid_viewport(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                render_camera(EnvironmentRenderer(d),Environment((10,10),()),
                              CameraState((5,5)),(0,10))
