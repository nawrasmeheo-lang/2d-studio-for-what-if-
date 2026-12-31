import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.camera2d import CameraState
from rig2d.scene_fx import EffectsPlan,ShadowPass,render_environment_fx
from rig2d.shadows2d import Occluder
from rig2d.atmosphere import Atmosphere
from rig2d.particles2d import ParticleStyle

class SceneEffectsTests(unittest.TestCase):
    def test_empty_plan_identity(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(100,100),(120,120,120,255)).save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((100,100),(Layer("a.png"),))
            c=CameraState((50,50))
            out=render_environment_fx(r,e,c,(100,100),0)
            self.assertEqual(out.getpixel((20,50)),(120,120,120,255))
    def test_shadow_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(100,100),(120,120,120,255)).save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((100,100),(Layer("a.png"),))
            c=CameraState((50,50))
            plan=EffectsPlan(shadows=(ShadowPass((30,50),(Occluder((50,30),(50,70)),)),))
            out=render_environment_fx(r,e,c,(100,100),0,plan)
            self.assertLess(out.getpixel((70,50))[0],out.getpixel((20,50))[0])
    def test_weather_changes_frame(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(100,100),(120,120,120,255)).save(Path(d)/"a.png")
            r=EnvironmentRenderer(d)
            e=Environment((100,100),(Layer("a.png"),))
            c=CameraState((50,50))
            plan=EffectsPlan(fog=Atmosphere(seed=3,density=.8),particles=(ParticleStyle("rain",30,3),))
            a=render_environment_fx(r,e,c,(100,100),0,plan)
            b=render_environment_fx(r,e,c,(100,100),1,plan)
            self.assertNotEqual(a.tobytes(),b.tobytes())
