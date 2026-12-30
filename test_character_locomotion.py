import math
import unittest
from character_engine import skeleton
from character_locomotion import stance, locomotion_frame, decorate_performance
from character_director import Performance

class LocomotionTests(unittest.TestCase):
    def setUp(self):
        self.p=Performance([{"action":"walk","start":0,"end":4,"from":0,"to":60}])
    def test_stance_range(self):
        for i in range(1001):
            self.assertTrue(0<=stance(i/1000)<=1)
        self.assertEqual(stance(0),0)
        self.assertEqual(stance(.5),0)
    def test_random_access(self):
        expected=decorate_performance(self.p,.2)
        for t in (1.3,.1,2.1,.7): decorate_performance(self.p,t)
        self.assertEqual(expected,decorate_performance(self.p,.2))
    def test_leg_lengths(self):
        for i in range(120):
            f=decorate_performance(self.p,i/30)
            pts=f.get("skeleton_override",skeleton(f))
            for s in ("l","r"):
                self.assertAlmostEqual(math.dist(pts["hip"],pts["knee_"+s]),30,places=5)
                self.assertAlmostEqual(math.dist(pts["knee_"+s],pts["foot_"+s]),30,places=5)
    def test_world_lock_during_stance(self):
        a=decorate_performance(self.p,.15)
        b=decorate_performance(self.p,.20)
        pa=a["skeleton_override"]; pb=b["skeleton_override"]
        self.assertAlmostEqual(a["x"]+pa["foot_l"][0],b["x"]+pb["foot_l"][0],places=5)
        self.assertAlmostEqual(a["root_y"]+pa["foot_l"][1],b["root_y"]+pb["foot_l"][1],places=5)
    def test_non_locomotion_unchanged(self):
        p=Performance([{"action":"attack","start":0,"end":1}])
        self.assertEqual(p.sample(.5),decorate_performance(p,.5))
    def test_public_api(self):
        self.assertEqual(self.p.sample_locked(.2),decorate_performance(self.p,.2))

if __name__=="__main__": unittest.main()
