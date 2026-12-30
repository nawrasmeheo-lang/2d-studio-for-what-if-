import unittest
from PIL import Image
from rig2d.core import Bone,Rig,Transform,Skin,Vertex
from rig2d.raster import Part,render_scene
class RasterTests(unittest.TestCase):
 def test_layer_and_opacity(self):
  rig=Rig([Bone("root",None,Transform())])
  skin=Skin([Vertex((0,0),(("root",1),)),Vertex((7,0),(("root",1),)),Vertex((0,7),(("root",1),))],[(0,1,2)])
  tex=Image.new("RGBA",(8,8),(255,0,0,255))
  part=Part(tex,skin,rig,opacity=.5)
  im=render_scene([part],{},(8,8),2)
  self.assertGreater(im.getpixel((1,1))[3],100)
  self.assertLess(im.getpixel((1,1))[3],150)
 def test_hidden(self):
  rig=Rig([Bone("root",None,Transform())])
  part=Part(Image.new("RGBA",(2,2)),Skin([],[]),rig,visible=False)
  self.assertEqual(render_scene([part],{},(2,2)).getbbox(),None)
