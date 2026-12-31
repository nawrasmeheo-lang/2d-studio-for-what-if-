import math
import unittest
from character_engine import ACTIONS, character_frame, skeleton, gait, keyframes
from character_director import fight_sequence
class CharacterTests(unittest.TestCase):
    def test_all_actions(self):
        for action in ACTIONS:
            for t in (0,.25,.5,.75,1,2):
                f=character_frame(action,t)
                self.assertEqual(len(f["joints"]),8)
                self.assertTrue(all(math.isfinite(x) for x in f["joints"].values()))
                self.assertEqual(len(skeleton(f)),11)
    def test_gait_opposition(self):
        p,_=gait(math.pi/2)
        self.assertAlmostEqual(p[0],-p[1])
        self.assertAlmostEqual(p[4],-p[5])
    def test_jump(self):
        self.assertLess(character_frame("jump",.5)["root_y"],character_frame("jump",0)["root_y"])
    def test_performance(self):
        perf=fight_sequence()
        self.assertGreater(perf.sample(1.5)["x"],perf.sample(.7)["x"])
        self.assertEqual(perf.sample(3.5)["expression"],"scared")
    def test_skeleton_lengths(self):
        p=skeleton(character_frame("attack",.45))
        self.assertAlmostEqual(math.dist(p["neck"],p["elbow_l"]),27)
        self.assertAlmostEqual(math.dist(p["elbow_l"],p["hand_l"]),27)
if __name__=="__main__": unittest.main()
