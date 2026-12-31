import unittest
from rig2d.video_export import iter_scene_frames

class Camera:
    pass

class Session:
    def __init__(self): self.times=[]; self.reset_count=0
    def reset(self): self.reset_count+=1
    def frame(self,t,camera,viewport,plan,quality,safe,background):
        from PIL import Image
        self.times.append(t)
        return Image.new("RGBA",viewport,(int(t*10),0,0,255))

class ExportTests(unittest.TestCase):
    def test_streams_exact_frames(self):
        s=Session()
        frames=list(iter_scene_frames(s,1,4,lambda t:Camera(),(4,4)))
        self.assertEqual(len(frames),4)
        self.assertEqual(s.times,[0,.25,.5,.75])
        self.assertEqual(s.reset_count,1)
    def test_plan_per_frame(self):
        s=Session(); plans=[]
        list(iter_scene_frames(s,1,2,lambda t:Camera(),(4,4),lambda t:plans.append(t) or None))
        self.assertEqual(plans,[0,.5])
    def test_invalid_fps(self):
        with self.assertRaises(ValueError):
            list(iter_scene_frames(Session(),1,0,lambda t:Camera(),(4,4)))
