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
    def test_frame_rate_independence(self):
        event=[MotionEvent(0,1,'run')]
        a=PerformancePlayer(Dummy(),event);b=PerformancePlayer(Dummy(),event)
        for i in range(16):a.advance(i/30)
        for i in range(31):b.advance(i/60)
        self.assertAlmostEqual(a.state.angular['torso'].position[0],b.state.angular['torso'].position[0],places=7)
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


    def test_viseme_cue_is_forwarded_to_character_render(self):
        class VisemeDummy(Dummy):
            def __init__(self):
                super().__init__()
                self._viseme_parts = {"AA": object()}
                self.rendered_viseme = None

            def render(self, pose, size, quality, safe, expression, viseme):
                self.rendered_viseme = viseme
                from PIL import Image
                return Image.new("RGBA", size, (255, 0, 0, 255))

        character = VisemeDummy()
        player = PerformancePlayer(character, phonemes=[
            {"start": 0.25, "end": 0.5, "shape": "AA"}
        ])
        frame = player.frame(0.3, (16, 16))
        self.assertEqual(character.rendered_viseme, "AA")
        self.assertEqual(frame.getpixel((0, 0)), (255, 0, 0, 255))

if __name__=="__main__":unittest.main()
