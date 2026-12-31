import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.camera2d import CameraState
from rig2d.depth_compositor import Surface
from rig2d.frame_pipeline import FramePipeline,FramePlan,EffectLayer
from rig2d.particles2d import ParticleStyle
from rig2d.scene_lighting import LightingPlan
from rig2d.point_lights import PointLight

class PipelineTests(unittest.TestCase):
    def make(self,d):
        Image.new("RGBA",(20,20),(100,100,100,255)).save(Path(d)/"bg.png")
        return FramePipeline(EnvironmentRenderer(d),Environment((20,20),(Layer("bg.png"),)))
    def test_actor_above_background(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.make(d); actor=Image.new("RGBA",(20,20),(255,0,0,255))
            out=p.render(CameraState((10,10)),(20,20),0,[Surface(actor,1)])
            self.assertEqual(out.getpixel((10,10)),(255,0,0,255))
    def test_light_affects_actor(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.make(d); actor=Image.new("RGBA",(20,20),(200,100,50,255))
            plan=FramePlan(lighting=LightingPlan((0,0,0),(PointLight((10,10),3),)))
            out=p.render(CameraState((10,10)),(20,20),0,[Surface(actor,1)],plan)
            self.assertEqual(out.getpixel((10,10)),(200,100,50,255))
            self.assertEqual(out.getpixel((0,0)),(0,0,0,255))
    def test_effect_behind_actor(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.make(d); actor=Image.new("RGBA",(20,20),(255,0,0,255))
            plan=FramePlan(effects=(EffectLayer(.5,ParticleStyle("rain",30,3)),))
            out=p.render(CameraState((10,10)),(20,20),1,[Surface(actor,1)],plan)
            self.assertEqual(out.getpixel((10,10)),(255,0,0,255))
    def test_invalid_time(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): self.make(d).render(CameraState((10,10)),(20,20),float("nan"))
