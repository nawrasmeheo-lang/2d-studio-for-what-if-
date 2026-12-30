import math
import unittest
from character_physics import ik_two_bone, blend_frames, foot_contact, face_controls
from character_engine import character_frame
class PhysicsTests(unittest.TestCase):
    def test_ik_reachable(self):
        j,e=ik_two_bone((0,0),(30,20),25,25)
        self.assertAlmostEqual(math.dist((0,0),j),25)
        self.assertAlmostEqual(math.dist(j,e),25)
        self.assertAlmostEqual(e[0],30)
        self.assertAlmostEqual(e[1],20)
    def test_ik_unreachable(self):
        j,e=ik_two_bone((0,0),(100,0),25,25)
        self.assertLessEqual(math.dist((0,0),e),50)
        self.assertAlmostEqual(math.dist(j,e),25)
    def test_blend(self):
        a=character_frame("idle",0)
        b=character_frame("attack",.5)
        self.assertEqual(blend_frames(a,b,0)["joints"],a["joints"])
        self.assertEqual(blend_frames(a,b,1)["joints"],b["joints"])
    def test_contacts(self):
        self.assertTrue(all(0<=foot_contact(i/100,s)<=1 for i in range(100) for s in ("l","r")))
    def test_face(self):
        self.assertEqual(face_controls("angry")["brow"],-.8)
if __name__=="__main__": unittest.main()
