import unittest
from PIL import Image
from rig2d.depth_compositor import Surface,composite_depth

class DepthTests(unittest.TestCase):
    def test_depth_order(self):
        red=Image.new("RGBA",(1,1),"red")
        blue=Image.new("RGBA",(1,1),"blue")
        self.assertEqual(composite_depth((1,1),[Surface(red,2),Surface(blue,1)]).getpixel((0,0)),(255,0,0,255))
    def test_stable_order(self):
        a=Image.new("RGBA",(1,1),"red")
        b=Image.new("RGBA",(1,1),"blue")
        self.assertEqual(composite_depth((1,1),[Surface(a,0),Surface(b,0)]).getpixel((0,0)),(0,0,255,255))
    def test_opacity(self):
        a=Image.new("RGBA",(1,1),"red")
        self.assertEqual(composite_depth((1,1),[Surface(a,0,.5)]).getpixel((0,0))[3],128)
