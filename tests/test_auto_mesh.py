import unittest
from PIL import Image,ImageDraw
from rig2d.core import Rig,Bone,Transform
from rig2d.auto_mesh import segment_distance,bone_segments,auto_weights,grid_skin
from rig2d.raster import Part

class AutoMeshTests(unittest.TestCase):
    def setUp(self):
        self.rig=Rig([Bone("root",None,Transform(4,4)),Bone("arm","root",Transform(12,0))])
    def test_distance(self):
        self.assertAlmostEqual(segment_distance((5,3),(0,0),(10,0)),3)
        self.assertAlmostEqual(segment_distance((13,4),(0,0),(10,0)),5)
    def test_weights_normalized(self):
        w=auto_weights((10,10),bone_segments(self.rig))
        self.assertAlmostEqual(sum(v for _,v in w),1)
        self.assertEqual(len(w),2)
    def test_empty(self):
        s=grid_skin(Image.new("RGBA",(32,32)),self.rig)
        self.assertEqual(s.vertices,[])
        self.assertEqual(s.triangles,[])
    def test_alpha_mesh(self):
        im=Image.new("RGBA",(32,32))
        ImageDraw.Draw(im).rectangle((4,4,20,12),fill="white")
        s=grid_skin(im,self.rig,step=4)
        s.validate(self.rig)
        self.assertTrue(s.triangles)
        self.assertEqual(s.deform(self.rig,{}),[v.point for v in s.vertices])
    def test_raster(self):
        im=Image.new("RGBA",(32,32))
        ImageDraw.Draw(im).rectangle((4,4,20,12),fill="white")
        s=grid_skin(im,self.rig,step=4)
        out=Part(im,s,self.rig).render({},(32,32),1)
        self.assertGreater(out.getpixel((10,8))[3],0)
    def test_invalid(self):
        with self.assertRaises(ValueError):auto_weights((0,0),{})
        with self.assertRaises(ValueError):grid_skin(Image.new("RGBA",(4,4)),self.rig,0)

if __name__=="__main__":unittest.main()
