import unittest
from PIL import Image
from mesh_skin import Vertex,deform,bary,render,composite,validate
class MeshTests(unittest.TestCase):
 def setUp(self):
  self.v=[Vertex((0,0),(("a",1),)),Vertex((7,0),(("b",1),)),Vertex((0,7),(("a",1),)),Vertex((7,7),(("b",1),))]
  self.t=[(0,1,2),(1,3,2)];self.r={'a':(0,0),'b':(7,0)}
 def test_identity(self):
  for v in self.v:self.assertEqual(deform(v,self.r,self.r),v.uv)
 def test_move(self):self.assertEqual(deform(self.v[1],self.r,{'a':(0,0),'b':(10,2)}),(10,2))
 def test_bary(self):
  self.assertEqual(bary((.25,.25),(0,0),(1,0),(0,1)),(.5,.25,.25))
  self.assertIsNone(bary((0,0),(0,0),(1,1),(2,2)))
 def test_render(self):
  im=Image.new('RGBA',(8,8),(200,30,40,128)); out=render(im,self.v,self.t,self.r,self.r,(8,8),2)
  self.assertGreater(out.getpixel((3,3))[3],120)
  self.assertEqual(composite(Image.new('RGBA',(8,8)),[out]).getpixel((3,3)),out.getpixel((3,3)))
 def test_invalid(self):self.assertTrue(validate([Vertex((0,0),(("x",1),))],[],self.r))
if __name__=='__main__':unittest.main()
