import unittest
from rig2d.addon_session import AnimationSession
from rig2d.core import Rig,Bone,Transform,Skin,Vertex
from rig2d.animation import Clip

class SessionTests(unittest.TestCase):
    def test_frame_and_cleanup(self):
        rig=Rig([Bone("root",None,Transform())])
        skin=Skin([Vertex((0,0),(("root",1),))],[])
        clip=Clip({"root":[(0,Transform()),(1,Transform(x=10))]},1)
        with AnimationSession() as session:
            self.assertAlmostEqual(session.frame(rig,skin,clip,.5)[0][0],5)
        with self.assertRaises(RuntimeError):
            session.sample(clip,.5)
        self.assertEqual(session.runtime.registry.snapshot(),())

    def test_multiple_frames(self):
        with AnimationSession() as session:
            clip=Clip({},1,True)
            self.assertEqual(session.sample(clip,2),{})

if __name__=="__main__":
    unittest.main()
