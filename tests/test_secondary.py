import unittest
from math import hypot
from rig2d.secondary import Spring,spring_step,SecondaryChain,FootLock,lock_foot,balance_offset
from rig2d.motion_controller import MotionEvent,MotionController
from rig2d.core import Bone,Rig,Transform

class SecondaryTests(unittest.TestCase):
    def test_spring_converges(self):
        s=Spring((10.,0.))
        for _ in range(120):s=spring_step(s,(0.,0.),1/60)
        self.assertAlmostEqual(s.position[0],0,places=3)
    def test_variable_step_critical(self):
        a=Spring((10.,0.),(2.,0.))
        one=spring_step(a,(0.,0.),.1)
        two=spring_step(spring_step(a,(0.,0.),.05),(0.,0.),.05)
        self.assertAlmostEqual(one.position[0],two.position[0])
    def test_all_damping_regimes(self):
        for damping in (.5,1,2):
            self.assertTrue(all(abs(x)<1e4 for x in spring_step(Spring((1.,2.)),(0.,0.),1,damping=damping).position))
    def test_chain_lengths(self):
        chain=SecondaryChain([10,8,6]);state=chain.rest((0,0))
        for i in range(60):state=chain.step(state,(i*.2,0),(0,1),1/60,wind=(10,0))
        for a,b,l in zip(state.points,state.points[1:],chain.lengths):self.assertAlmostEqual(hypot(b[0]-a[0],b[1]-a[1]),l)
    def test_chain_pinned(self):
        chain=SecondaryChain([10]);state=chain.rest((0,0));state=chain.step(state,(20,30),(0,1),.1)
        self.assertEqual(state.points[0],(20,30))
    def test_foot_hysteresis(self):
        state,p=lock_foot(FootLock(),(1,2),.9)
        state,p=lock_foot(state,(8,9),.5)
        self.assertEqual(p,(1,2))
        state,p=lock_foot(state,(8,9),.1)
        self.assertEqual(p,(8,9))
    def test_balance(self):
        self.assertEqual(balance_offset((0,0),(20,0),1,4),4)
    def test_motion(self):
        rig=Rig([Bone("root",None,Transform()),Bone("torso","root",Transform()),Bone("left_upper_leg","root",Transform())])
        ctl=MotionController(rig)
        p=ctl.sample(.25,[MotionEvent(0,1,"walk")])
        self.assertNotEqual(p["left_upper_leg"].rotation,0)
    def test_event_end(self):
        self.assertEqual(MotionEvent(0,1,"run").weight(1),0)
    def test_invalid(self):
        with self.assertRaises(ValueError):SecondaryChain([0])
        with self.assertRaises(ValueError):spring_step(Spring((0,0)),(0,0),-.1)

    def test_secondary_chain_remains_finite_after_large_time_step(self):
        chain = SecondaryChain([12, 8, 5], frequency=9, damping=.8)
        state = chain.rest((0, 0))
        result = chain.step(state, (25, 10), (0, 1), .75, wind=(20, 0))
        self.assertTrue(all(all(abs(v) < 1e6 for v in p) for p in result.points))
        for a, b, length in zip(result.points, result.points[1:], chain.lengths):
            self.assertAlmostEqual(hypot(b[0] - a[0], b[1] - a[1]), length)

    def test_foot_contact_rejects_non_finite_confidence(self):
        with self.assertRaises(ValueError):
            lock_foot(FootLock(), (0, 0), float("nan"))

    def test_foot_lock_rejects_invalid_anchor_and_planted_flag(self):
        with self.assertRaises(ValueError):
            FootLock((float("inf"), 0), True)
        with self.assertRaises(ValueError):
            FootLock((0, 0), 1)

    def test_lock_foot_rejects_invalid_state_and_threshold(self):
        with self.assertRaises(TypeError):
            lock_foot(None, (0, 0), 0.8)
        with self.assertRaises(ValueError):
            lock_foot(FootLock(), (0, 0), 0.8, threshold=float("nan"))

if __name__=="__main__":unittest.main()
