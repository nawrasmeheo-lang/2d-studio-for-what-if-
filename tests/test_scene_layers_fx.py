import unittest
from PIL import Image
from rig2d.camera2d import CameraState
from rig2d.depth_compositor import Surface
from rig2d.scene_layers_fx import render_layered_fx,SoftShadowSurface
from rig2d.shadows2d import Occluder

class LayeredEffectsTests(unittest.TestCase):
    def test_foreground_above_shadow(self):
        size=(100,100)
        bg=Image.new("RGBA",size,"white")
        fg=Image.new("RGBA",size)
        fg.putpixel((70,50),(255,0,0,255))
        shadow=SoftShadowSurface((30,50),(Occluder((50,30),(50,70)),),1,180,0)
        out=render_layered_fx(size,[Surface(bg,0),Surface(fg,2)],CameraState((50,50)),[shadow])
        self.assertEqual(out.getpixel((70,50)),(255,0,0,255))
        self.assertLess(out.getpixel((70,51))[0],255)
    def test_empty(self):
        out=render_layered_fx((2,2),[],CameraState((1,1)))
        self.assertIsNone(out.getbbox())
