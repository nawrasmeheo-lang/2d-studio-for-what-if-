import unittest
from math import hypot
from rig2d.core import Rig,Bone,Transform,apply
from rig2d.secondary_rig import ChainBinding,SecondaryRig
from rig2d.motion_controller import MotionEvent,MotionController
from rig2d.playback import PerformancePlayer

class Dummy:
    def __init__(self,rig):self.rig=rig;self.parts=[]

def make_rig():
    return Rig([Bone("root",None,Transform()),Bone("torso","root",Transform(2,3)),Bone("hair1","torso",Transform(0,5)),Bone("hair2","hair1",Transform(0,5)),Bone("hair3","hair2",Transform(0,5))])

def binding():
    return ChainBinding("torso",("hair1","hair2","hair3"),(5,5,5))

class IntegrationTests(unittest.TestCase):
    def test_terminal_bone_rotates_with_wind(self):
        r=make_rig();s=SecondaryRig(r,[binding()]);state={}
        for _ in range(60):pose,state=s.step({},state,1/60,(80,0),(0,0))
        self.assertNotAlmostEqual(pose["hair3"].rotation,0,places=3)
        world=r.world(pose)
        for i,n in enumerate(binding().bones):
            p=apply(world[n],(0,0));q=state[0].points[i]
            self.assertAlmostEqual(p[0],q[0],places=5)
            self.assertAlmostEqual(p[1],q[1],places=5)
    def test_rest_reconstruction(self):
        r=make_rig();s=SecondaryRig(r,[binding()]);pose,_=s.step({}, {},0)
        for n in binding().bones:
            self.assertAlmostEqual(pose[n].rotation,0)
            self.assertAlmostEqual(pose[n].x,r.bones[n].rest.x)
            self.assertAlmostEqual(pose[n].y,r.bones[n].rest.y)
    def test_fractional_samples_do_not_change_history(self):
        r=make_rig();args=dict(chain_bindings=[binding()],wind=(30,0),secondary_bones=())
        a=PerformancePlayer(Dummy(r),**args);b=PerformancePlayer(Dummy(r),**args)
        expected=a.advance(.5)
        for t in (.013,.041,.099,.207,.331,.499):b.advance(t)
        self.assertEqual(expected,b.advance(.5))
        self.assertEqual(a.state.chains,b.state.chains)
    def test_travel_persists_after_event(self):
        r=make_rig();m=MotionController(r);e=MotionEvent(1,2,"walk",1,100)
        self.assertEqual(m.sample(0,[e])["root"].x,0)
        self.assertAlmostEqual(m.sample(2,[e])["root"].x,100)
        self.assertAlmostEqual(m.sample(5,[e])["root"].x,100)
        self.assertAlmostEqual(m.sample(1.5,[e])["root"].x,50)
    def test_reverse_travel(self):
        e=MotionEvent(0,1,"run",.5,-100)
        self.assertAlmostEqual(e.displacement(1),-50)
    def test_reject_nonlocomotion_travel(self):
        with self.assertRaises(ValueError):MotionController(make_rig()).sample(.5,[MotionEvent(0,1,"jump",1,10)])

if __name__=="__main__":unittest.main()
