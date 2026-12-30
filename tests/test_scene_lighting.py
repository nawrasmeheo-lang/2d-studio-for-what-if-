import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.camera2d import CameraState
from rig2d.scene_lighting import LightingPlan,render_lit_environment
from rig2d.point_lights import PointLight

class SceneLightingTests(unittest.TestCase):
    def test_default_preserves_background(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new("RGBA",(10,10),(80,90,100,255))
            im.save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((10,10),(Layer("a.png"),))
            out=render_lit_environment(r,e,CameraState((5,5)),(10,10))
            self.assertEqual(out.getpixel((5,5)),(80,90,100,255))
    def test_black_ambient_with_center_light(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new("RGBA",(10,10),(100,100,100,255))
            im.save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((10,10),(Layer("a.png"),))
            plan=LightingPlan((0,0,0),(PointLight((5,5),2),))
            out=render_lit_environment(r,e,CameraState((5,5)),(10,10),plan)
            self.assertEqual(out.getpixel((5,5)),(100,100,100,255))
            self.assertEqual(out.getpixel((0,0)),(0,0,0,255))
