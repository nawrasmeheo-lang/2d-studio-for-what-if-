import math,unittest
from rig2d.core import Transform,Bone,Rig,Vertex,Skin,apply,inverse
from rig2d.animation import Clip
class RigTests(unittest.TestCase):
 def setUp(self):
  self.r=Rig([Bone("root",None,Transform(5,4)),Bone("arm","root",Transform(10,0))])
 def test_inverse(self):
  m=Transform(3,7,.5,2,3).matrix()
  p=apply(inverse(m),apply(m,(8,9)))
  self.assertAlmostEqual(p[0],8);self.assertAlmostEqual(p[1],9)
 def test_bind_identity(self):
  s=Skin([Vertex((20,4),(("arm",1),))],[])
  self.assertEqual(s.deform(self.r,{}),[(20,4)])
 def test_rotation(self):
  s=Skin([Vertex((16,4),(("arm",1),))],[])
  x,y=s.deform(self.r,{"arm":Transform(10,0,math.pi/2)})[0]
  self.assertAlmostEqual(x,15);self.assertAlmostEqual(y,5)
 def test_cycle(self):
  with self.assertRaises(ValueError):Rig([Bone("a","b",Transform()),Bone("b","a",Transform())])
 def test_weights(self):
  s=Skin([Vertex((15,4),(("root",1),("arm",1)))],[])
  self.assertAlmostEqual(s.deform(self.r,{"arm":Transform(12,0)})[0][0],16)
 def test_clip(self):
  c=Clip({"a":[(0,Transform()),(1,Transform(10))]},1)
  self.assertEqual(c.sample(.5)["a"].x,5)
  self.assertEqual(Clip(c.tracks,1,True).sample(1),c.sample(0))
 def test_angle_wrap(self):
  self.assertAlmostEqual(abs(Transform(rotation=3.1).blend(Transform(rotation=-3.1),.5).rotation),math.pi)
if __name__=="__main__":unittest.main()
