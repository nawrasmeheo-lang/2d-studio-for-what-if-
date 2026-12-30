import unittest
from rig2d.core import Rig,Bone,Transform,apply
from rig2d.contact_rig import LegBinding,ContactRig,gait_contacts
from rig2d.motion_controller import MotionEvent

def make_rig():
    return Rig([Bone("root",None,Transform()),Bone("upper","root",Transform(0,0)),Bone("lower","upper",Transform(0,10)),Bone("foot","lower",Transform(0,10))])

class ContactTests(unittest.TestCase):
    def test_hierarchy_validation(self):
        with self.assertRaises(ValueError):ContactRig(make_rig(),[LegBinding("upper","foot","lower")])
    def test_anchor_survives_root_translation(self):
        r=make_rig();solver=ContactRig(r,[LegBinding("upper","lower","foot")])
        pose,state=solver.step({n:b.rest for n,b in r.bones.items()},{},{1:1})
        anchor=state[0].anchor
        moved=dict(pose);moved["root"]=Transform(3,2)
        out,state=solver.step(moved,state,{1:1})
        ankle=apply(r.world(out)["foot"],(0,0))
        self.assertAlmostEqual(ankle[0],anchor[0],places=5)
        self.assertAlmostEqual(ankle[1],anchor[1],places=5)
    def test_release(self):
        r=make_rig();solver=ContactRig(r,[LegBinding("upper","lower","foot")])
        pose,state=solver.step({n:b.rest for n,b in r.bones.items()},{},{1:1})
        _,state=solver.step(pose,state,{1:0})
        self.assertFalse(state[0].planted)
    def test_jump_reduces_contact(self):
        events=[MotionEvent(0,2,"walk"),MotionEvent(0,2,"jump")]
        self.assertLess(max(gait_contacts(1,events).values()),1)
    def test_nonuniform_scale_rejected(self):
        r=make_rig();solver=ContactRig(r,[LegBinding("upper","lower","foot")])
        pose={n:b.rest for n,b in r.bones.items()};pose["upper"]=Transform(0,0,0,2,1)
        with self.assertRaises(ValueError):solver.step(pose,{}, {1:1})

if __name__=="__main__":unittest.main()
