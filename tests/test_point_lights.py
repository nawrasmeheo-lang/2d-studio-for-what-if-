import unittest
from PIL import Image
from rig2d.camera2d import CameraState
from rig2d.point_lights import PointLight,light_map,illuminate

class PointLightTests(unittest.TestCase):
    def setUp(self): self.camera=CameraState((5,5))
    def test_center_and_edge(self):
        m=light_map((10,10),self.camera,[PointLight((5,5),3)])
        self.assertEqual(m.getpixel((5,5)),(255,255,255))
        self.assertEqual(m.getpixel((8,5)),(0,0,0))
    def test_additive_clipping(self):
        l=PointLight((5,5),2,intensity=.8)
        m=light_map((10,10),self.camera,[l,l])
        self.assertEqual(m.getpixel((5,5)),(255,255,255))
    def test_camera_zoom(self):
        m=light_map((10,10),CameraState((5,5),2),[PointLight((5,5),2)])
        self.assertGreater(m.getpixel((8,5))[0],0)
    def test_alpha_and_ambient(self):
        im=Image.new("RGBA",(10,10),(200,100,50,73))
        out=illuminate(im,self.camera,[],(0,0,0))
        self.assertEqual(out.getpixel((0,0)),(0,0,0,73))
        out=illuminate(im,self.camera,[])
        self.assertEqual(out.getpixel((0,0)),(200,100,50,73))
    def test_invalid(self):
        with self.assertRaises(ValueError): PointLight((0,0),0)
