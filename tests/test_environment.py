import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer

class EnvironmentTests(unittest.TestCase):
    def test_depth_order(self):
        e=Environment((20,20),(Layer("front",2),Layer("back",0)))
        self.assertEqual([x.asset for x in e.ordered_layers()],["back","front"])
    def test_parallax(self):
        e=Environment((20,20),(Layer("a",0),Layer("b",.5),Layer("c",1)))
        self.assertEqual([p for _,p in e.projected_layers((10,4))],[(0,0),(-5,-2),(-10,-4)])
    def test_render_and_cache(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(8,8),(255,0,0,255)).save(Path(d)/"red.png")
            Image.new("RGBA",(8,8),(0,0,255,128)).save(Path(d)/"blue.png")
            renderer=EnvironmentRenderer(d)
            e=Environment((8,8),(Layer("blue.png",1),Layer("red.png",0)))
            image=renderer.render(e)
            self.assertEqual(image.getpixel((0,0)),(127,0,128,255))
            renderer.render(e,(2,0))
            self.assertEqual(len(renderer.cache),2)
            renderer.clear()
            self.assertFalse(renderer.cache)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            renderer=EnvironmentRenderer(d)
            with self.assertRaises(ValueError): renderer.image("../outside.png")
    def test_validation(self):
        with self.assertRaises(ValueError): Layer("x",-1)
        with self.assertRaises(ValueError): Layer("x",opacity=2)
        with self.assertRaises(ValueError): Environment((0,20),())
        with self.assertRaises(ValueError): Environment((20,20),(),{"a":(float("nan"),0)})
