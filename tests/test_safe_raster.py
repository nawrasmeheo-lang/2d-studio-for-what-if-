import unittest
from PIL import Image
from rig2d.core import Bone,Rig,Transform,Vertex,Skin
from rig2d.raster import Part,render_scene

class SafeRasterTests(unittest.TestCase):
    def setUp(self):
        self.rig=Rig([Bone("root",None,Transform()),Bone("tip","root",Transform(10,0))])
        self.skin=Skin([Vertex((0,0),(("root",1),)),Vertex((10,0),(("tip",1),)),Vertex((0,10),(("root",1),))],[(0,1,2)])
        self.texture=Image.new("RGBA",(16,16),"white")
        self.part=Part(self.texture,self.skin,self.rig)
    def test_safe_rest(self):
        im=self.part.render({},(16,16),1,safe=True)
        self.assertEqual(im.getpixel((2,2)),(255,255,255,255))
    def test_safe_extreme_pose(self):
        im=self.part.render({"tip":Transform(-10,0)},(16,16),1,safe=True)
        self.assertGreater(im.getchannel("A").getbbox()[2],0)
    def test_scene_safe(self):
        im=render_scene([self.part],{},(16,16),1,safe=True)
        self.assertEqual(im.size,(16,16))
    def test_hidden(self):
        self.part.visible=False
        self.assertIsNone(self.part.render({},(16,16),1,safe=True).getbbox())

if __name__=="__main__":unittest.main()
