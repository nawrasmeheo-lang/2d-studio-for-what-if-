import unittest
from organic_geometry import Pose,IDLE,TALK,SIT,motion,ribbon,hand
class GeometryTests(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(Pose.blend(IDLE,TALK,0),IDLE)
        self.assertEqual(Pose.blend(IDLE,TALK,1),TALK)
    def test_midpoint(self):
        p=Pose.blend(IDLE,TALK,.5)
        self.assertAlmostEqual(p.wrist[0],60)
        self.assertAlmostEqual(p.wrist[1],-60)
    def test_closed(self):
        for path in [ribbon((0,0),(10,20),4,2),hand((0,0),0)]:
            self.assertTrue(path.endswith('Z'))
    def test_degenerate(self):
        with self.assertRaises(ValueError): ribbon((0,0),(0,0),2,2)
    def test_cycle(self):
        self.assertEqual(motion(0),motion(4))
if __name__=='__main__': unittest.main()
