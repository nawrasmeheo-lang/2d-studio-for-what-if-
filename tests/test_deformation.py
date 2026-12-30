import unittest
from math import pi
from rig2d.core import Bone,Rig,Transform,Vertex,Skin
from rig2d.deformation import area,inspect_mesh,safe_deform

class DeformationTests(unittest.TestCase):
    def setUp(self):
        self.rig=Rig([Bone("root",None,Transform()),Bone("tip","root",Transform(10,0))])
        self.skin=Skin([Vertex((0,0),(("root",1),)),Vertex((10,0),(("tip",1),)),Vertex((0,10),(("root",1),))],[(0,1,2)])
    def test_area(self):
        self.assertEqual(area((0,0),(10,0),(0,10)),50)
    def test_rest(self):
        points,t,report=safe_deform(self.skin,self.rig,{})
        self.assertEqual(t,1)
        self.assertTrue(report.valid)
    def test_inverted(self):
        report=inspect_mesh(self.skin,[(0,0),(-10,0),(0,10)])
        self.assertEqual(report.inverted,(0,))
    def test_collapse(self):
        report=inspect_mesh(self.skin,[(0,0),(0,0),(0,10)])
        self.assertEqual(report.collapsed,(0,))
    def test_safe_limit(self):
        points,t,report=safe_deform(self.skin,self.rig,{"tip":Transform(-10,0)},iterations=20)
        self.assertLess(t,1)
        self.assertTrue(report.valid)
        self.assertGreater(area(*points),0)
    def test_invalid(self):
        with self.assertRaises(ValueError):inspect_mesh(self.skin,[])
        with self.assertRaises(ValueError):safe_deform(self.skin,self.rig,{"missing":Transform()})

if __name__=="__main__":unittest.main()
