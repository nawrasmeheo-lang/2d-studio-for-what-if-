import unittest
from PIL import Image
from rig2d.lighting import Grade, apply_grade

class LightingTests(unittest.TestCase):
    def test_identity(self):
        im=Image.new("RGBA",(1,1),(23,120,240,71))
        self.assertEqual(apply_grade(im,Grade()).getpixel((0,0)),(23,120,240,71))
    def test_exposure(self):
        im=Image.new("RGBA",(1,1),(128,128,128,99))
        r,g,b,a=apply_grade(im,Grade(exposure=1)).getpixel((0,0))
        self.assertTrue(175<=r<=176)
        self.assertEqual((r,g,b,a),(r,r,r,99))
    def test_saturation_zero(self):
        im=Image.new("RGBA",(1,1),(255,0,0,255))
        r,g,b,a=apply_grade(im,Grade(saturation=0)).getpixel((0,0))
        self.assertEqual(r,g)
        self.assertEqual(g,b)
    def test_tint(self):
        im=Image.new("RGBA",(1,1),(255,255,255,10))
        self.assertEqual(apply_grade(im,Grade(tint=(1,0,0))).getpixel((0,0)),(255,0,0,10))
    def test_invalid(self):
        for kw in (dict(exposure=17),dict(tint=(1,-1,1)),dict(saturation=float("nan"))):
            with self.assertRaises(ValueError): Grade(**kw)
