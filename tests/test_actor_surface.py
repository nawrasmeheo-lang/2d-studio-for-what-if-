import unittest
from PIL import Image
from rig2d.actor_surface import ActorPlacement,actor_surface
from rig2d.camera2d import CameraState

class Player:
    def frame(self,t,size,quality=2,safe=True):
        im=Image.new("RGBA",size)
        im.putpixel((2,2),(255,0,0,255))
        return im

class ActorSurfaceTests(unittest.TestCase):
    def test_anchor(self):
        p=ActorPlacement((5,5),(2,2))
        s=actor_surface(Player(),0,CameraState((5,5)),(10,10),p)
        self.assertEqual(s.image.getpixel((5,5)),(255,0,0,255))
    def test_camera_translation(self):
        p=ActorPlacement((5,5),(2,2))
        s=actor_surface(Player(),0,CameraState((3,5)),(10,10),p)
        self.assertEqual(s.image.getpixel((7,5)),(255,0,0,255))
    def test_invalid_scale(self):
        with self.assertRaises(ValueError): ActorPlacement((0,0),(0,0),scale=0)
