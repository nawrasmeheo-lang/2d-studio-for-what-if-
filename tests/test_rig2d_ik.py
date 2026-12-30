import unittest,math
from rig2d.ik import solve
class IKTests(unittest.TestCase):
 def test_reachable(self):
  j,t=solve((0,0),(3,0),2,2)
  self.assertAlmostEqual(math.hypot(*j),2)
  self.assertAlmostEqual(math.dist(j,t),2)
  self.assertAlmostEqual(t[0],3)
 def test_clamp(self):
  j,t=solve((0,0),(100,0),2,2)
  self.assertLessEqual(t[0],4)
 def test_bend(self):
  a,_=solve((0,0),(3,0),2,2,1)
  b,_=solve((0,0),(3,0),2,2,-1)
  self.assertAlmostEqual(a[1],-b[1])
 def test_invalid(self):
  with self.assertRaises(ValueError):solve((0,0),(1,1),0,1)
if __name__=="__main__":unittest.main()
