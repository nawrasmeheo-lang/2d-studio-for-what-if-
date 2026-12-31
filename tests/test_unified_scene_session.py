import tempfile
import unittest
from pathlib import Path
from PIL import Image
from rig2d.environment import Environment,Layer
from rig2d.environment_render import EnvironmentRenderer
from rig2d.camera2d import CameraState
from rig2d.actor_surface import ActorPlacement
from rig2d.unified_scene_session import ActorTrack,UnifiedSceneSession

class Player:
    def __init__(self): self.calls=[]; self.resets=0
    def frame(self,t,size,quality=2,safe=True):
        self.calls.append(t)
        im=Image.new("RGBA",size)
        im.putpixel((2,2),(255,0,0,255))
        return im
    def reset(self): self.resets+=1

class UnifiedTests(unittest.TestCase):
    def test_persistent_actor(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new("RGBA",(10,10),"white").save(Path(d)/"bg.png")
            player=Player()
            session=UnifiedSceneSession(EnvironmentRenderer(d),Environment((10,10),(Layer("bg.png"),)),[ActorTrack(player,lambda t:ActorPlacement((5,5),(2,2)))])
            camera=CameraState((5,5))
            self.assertEqual(session.frame(0,camera,(10,10)).getpixel((5,5)),(255,0,0,255))
            session.frame(1,camera,(10,10))
            self.assertEqual(player.calls,[0,1])
            with self.assertRaises(ValueError): session.frame(.5,camera,(10,10))
            session.reset()
            session.frame(.5,camera,(10,10))
            self.assertEqual(player.resets,1)
