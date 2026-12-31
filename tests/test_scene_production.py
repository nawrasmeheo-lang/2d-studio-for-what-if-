import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.scene_schema import Scene,Actor,CameraKey
from rig2d.scene_production import build_scene_session

class Player:
    def frame(self,t,size,quality=2,safe=True):
        return Image.new("RGBA",size,(255,0,0,255))
    def reset(self): pass

class SceneProductionTests(unittest.TestCase):
    def test_build_scene(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(20,20),"white").save(Path(d)/"bg.png")
            env=Environment((20,20),(Layer("bg.png"),),{"center":(10,10)})
            scene=Scene(env,2,(Actor("hero","hero.json","center"),),(CameraKey(0,(10,10),1),))
            session,camera=build_scene_session(scene,EnvironmentRenderer(d),{"hero":Player()},(20,20))
            out=session.frame(0,camera(0),(20,20))
            self.assertEqual(out.getpixel((10,10)),(255,0,0,255))
    def test_missing_player(self):
        env=Environment((10,10),(),{"center":(5,5)})
        scene=Scene(env,1,(Actor("hero","hero.json","center"),))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyError): build_scene_session(scene,EnvironmentRenderer(d),{},(10,10))
