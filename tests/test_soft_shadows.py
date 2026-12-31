import unittest
from rig2d.camera2d import CameraState
from rig2d.shadows2d import Occluder,shadow_mask
from rig2d.soft_shadows import soft_shadow_mask

class SoftShadowTests(unittest.TestCase):
    def test_zero_matches_hard(self):
        c=CameraState((50,50)); o=[Occluder((50,30),(50,70))]
        self.assertEqual(soft_shadow_mask((100,100),c,(30,50),o,180,0).tobytes(),shadow_mask((100,100),c,(30,50),o,180).tobytes())
    def test_blur_changes_mask(self):
        c=CameraState((50,50)); o=[Occluder((50,30),(50,70))]
        a=shadow_mask((100,100),c,(30,50),o)
        b=soft_shadow_mask((100,100),c,(30,50),o,180,5)
        self.assertNotEqual(a.tobytes(),b.tobytes())
    def test_negative_rejected(self):
        with self.assertRaises(ValueError): soft_shadow_mask((10,10),CameraState((5,5)),(0,0),[],feather=-1)
