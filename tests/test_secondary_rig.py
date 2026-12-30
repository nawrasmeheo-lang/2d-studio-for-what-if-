import unittest
from math import hypot
from rig2d.core import Rig,Bone,Transform,apply
from rig2d.secondary_rig import ChainBinding,SecondaryRig
from rig2d.playback import PerformancePlayer
from rig2d.motion_controller import MotionEvent

def rig():
    return Rig([Bone("root",None,Transform()),Bone("torso","root",Transform()),Bone("hair1","torso",Transform(0,5)),Bone("hair2","hair1",Transform(0,5)),Bone("hair3","hair2",Transform(0,5))])

class Dummy:
    def __init__(self):self.rig=rig();self.parts=[]

class SecondaryRigTests(unittest.TestCase):
    def binding(self):return ChainBinding("torso",("hair1","hair2","hair3"),(5,5,5))
    def test_rest(self):
        r=rig();s=SecondaryRig(r,[self.binding()]);pose,state=s.step({}, {},0)
        self.assertEqual(pose["hair1"],r.bones["hair1"].rest)
        self.assertEqual(len(state[0].points),4)
    def test_wind_moves_chain(self):
        r=rig();s=SecondaryRig(r,[self.binding()]);state={}
        for _ in range(60):pose,state=s.step({},state,1/60,(80,0),(0,0))
        self.assertGreater(state[0].points[-1][0],1)
    def test_lengths(self):
        r=rig();s=SecondaryRig(r,[self.binding()]);pose,state=s.step({}, {},.1,(20,0))
        points=state[0].points
        for a,b in zip(points,points[1:]):self.assertAlmostEqual(hypot(a[0]-b[0],a[1]-b[1]),5)
    def test_invalid_hierarchy(self):
        with self.assertRaises(ValueError):SecondaryRig(rig(),[ChainBinding("root",("hair2",),(5,))])
    def test_replay(self):
        p=PerformancePlayer(Dummy(),[MotionEvent(0,1,"run")],chain_bindings=[self.binding()],wind=(20,0))
        a=p.seek(.5);b=p.seek(.5)
        self.assertEqual(a,b)
        self.assertEqual(p.state.time,.5)
    def test_no_binding(self):
        s=SecondaryRig(rig(),[]);pose,state=s.step({}, {},.1)
        self.assertEqual(pose,{})
        self.assertEqual(state,{})

if __name__=="__main__":unittest.main()
