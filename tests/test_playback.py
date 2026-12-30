import unittest,tempfile
from pathlib import Path
from rig2d.core import Bone,Rig,Transform
from rig2d.motion_controller import MotionEvent
from rig2d.playback import PerformancePlayer
from rig2d.sequence import export_sequence

class Dummy:
    def __init__(self):
        self.rig=Rig([Bone("root",None,Transform()),Bone("torso","root",Transform()),Bone("head","torso",Transform(0,-10))]);self.parts=[]

class PlaybackTests(unittest.TestCase):
    def test_replay(self):
        p=PerformancePlayer(Dummy(),[MotionEvent(0,1,"run")])
        a=p.seek(.5);b=p.seek(.5)
        self.assertEqual(a,b)
    def test_monotonic(self):
        p=PerformancePlayer(Dummy());p.advance(.5)
        with self.assertRaises(ValueError):p.advance(.1)
    def test_reset(self):
        p=PerformancePlayer(Dummy());p.advance(.5);p.reset()
        self.assertEqual(p.state.time,0)
        self.assertEqual(p.state.angular,{})
    def test_frames(self):
        p=PerformancePlayer(Dummy())
        frames=list(p.frames(1,4,(16,16)))
        self.assertEqual(len(frames),4)
        self.assertEqual(frames[0].size,(16,16))
    def test_sequence(self):
        p=PerformancePlayer(Dummy())
        with tempfile.TemporaryDirectory() as d:
            m=export_sequence(p,d,1,4,(16,16))
            self.assertEqual(m["frames"],4)
            self.assertEqual(len(list(Path(d).glob("frame_*.png"))),4)
            self.assertTrue((Path(d)/"sequence.json").exists())

if __name__=="__main__":unittest.main()
