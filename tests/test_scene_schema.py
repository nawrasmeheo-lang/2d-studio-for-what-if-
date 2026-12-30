import unittest
from rig2d.environment import Environment
from rig2d.scene_schema import Actor,CameraKey,Scene
from rig2d.camera2d import sample_camera

class SceneTests(unittest.TestCase):
    def setUp(self): self.env=Environment((640,360),(),{"floor":(100,200)})
    def test_actor_anchor(self):
        scene=Scene(self.env,2,(Actor("hero","hero.png","floor"),))
        self.assertEqual(scene.actors[0].anchor,"floor")
        with self.assertRaises(ValueError): Scene(self.env,2,(Actor("hero","hero.png","missing"),))
    def test_camera_roundtrip(self):
        cam=sample_camera((CameraKey(0,(0,0)),CameraKey(2,(20,10),2)),1,(0,0))
        self.assertEqual(cam.center,(10,5))
        p=cam.project((30,40),(640,360))
        for a,b in zip(cam.unproject(p,(640,360)),(30,40)): self.assertAlmostEqual(a,b)
    def test_camera_clamp_and_validation(self):
        keys=(CameraKey(0,(0,0)),CameraKey(1,(10,0)))
        self.assertEqual(sample_camera(keys,4,(0,0)).center,(10,0))
        with self.assertRaises(ValueError): Scene(self.env,2,camera=(keys[1],keys[0]))
    def test_duplicate_actor(self):
        a=Actor("x","a.png","floor")
        with self.assertRaises(ValueError): Scene(self.env,2,(a,a))

if __name__=="__main__": unittest.main()
