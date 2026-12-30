import unittest
from character_dynamics import Capsule,capsules_overlap,attack_envelope,secondary
from character_face import face,blink
from character_combat import fight_frame
from character_engine import character_frame
class AdvancedTests(unittest.TestCase):
    def test_crossing_capsules(self):
        self.assertTrue(capsules_overlap(Capsule((0,0),(10,10),0),Capsule((0,10),(10,0),0)))
        self.assertFalse(capsules_overlap(Capsule((0,0),(1,0),.1),Capsule((3,0),(4,0),.1)))
    def test_blink(self):
        self.assertEqual(blink(0),0)
        self.assertAlmostEqual(blink(.12),1)
    def test_visemes(self):
        self.assertEqual(face(.5,phonemes=[dict(start=0,end=1,shape="O")])["mouth_width"],.4)
    def test_secondary_deterministic(self):
        f=character_frame("idle",0)
        self.assertEqual(secondary(f,1),secondary(f,1))
    def test_attack_bounded(self):
        self.assertTrue(all(-.251<=attack_envelope(i/100,0)<=1.001 for i in range(100)))
    def test_fight_random_access(self):
        a=fight_frame(1.1); fight_frame(.2)
        self.assertEqual(a,fight_frame(1.1))
if __name__=="__main__": unittest.main()
