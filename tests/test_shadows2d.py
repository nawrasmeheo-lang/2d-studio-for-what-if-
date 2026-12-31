import unittest
from rig2d.camera2d import CameraState
from rig2d.shadows2d import Occluder,shadow_mask

class ShadowTests(unittest.TestCase):
    def test_shadow_behind_wall(self):
        c=CameraState((50,50))
        m=shadow_mask((100,100),c,(30,50),[Occluder((50,30),(50,70))])
        self.assertEqual(m.getpixel((70,50)),180)
        self.assertEqual(m.getpixel((20,50)),0)
    def test_empty(self):
        m=shadow_mask((10,10),CameraState((5,5)),(1,1),[])
        self.assertEqual(m.getbbox(),None)
    def test_invalid(self):
        with self.assertRaises(ValueError): Occluder((1,1),(1,1))
