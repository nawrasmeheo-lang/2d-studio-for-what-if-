import unittest
from rig2d.core import Transform
from rig2d.pose_library import Cue,combine,breathing,gaze
class PerformanceTests(unittest.TestCase):
 def test_fades(self):
  c=Cue(0,2,"look")
  self.assertEqual(c.weight(0),0)
  self.assertEqual(c.weight(2),0)
  self.assertAlmostEqual(c.weight(.075),.5)
 def test_mix(self):
  b={"head":Transform()}
  p={"look":{"head":Transform(10)}}
  self.assertEqual(combine(b,p,[Cue(0,2,"look")],1)["head"].x,10)
  self.assertEqual(b["head"].x,0)
 def test_overlap(self):
  b={"head":Transform()}
  p={"a":{"head":Transform(10)},"b":{"head":Transform(20)}}
  self.assertEqual(combine(b,p,[Cue(0,2,"a"),Cue(0,2,"b")],1)["head"].x,20)
 def test_unknown(self):
  with self.assertRaises(ValueError):combine({}, {}, [Cue(0,2,"missing")],1)
 def test_breath(self):
  b={"torso":Transform()}
  self.assertGreater(breathing(b,1)["torso"].sy,1)
  self.assertEqual(breathing(b,1)["torso"].sx,1)
 def test_gaze(self):
  self.assertEqual(gaze((0,0),(10,0)),(.25,0))
  self.assertEqual(gaze((0,0),(0,0)),(0,0))
 def test_invalid(self):
  with self.assertRaises(ValueError):Cue(1,1,"x")
if __name__=="__main__":unittest.main()
