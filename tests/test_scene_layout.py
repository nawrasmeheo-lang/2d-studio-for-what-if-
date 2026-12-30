import unittest
from rig2d.environment import Environment
from rig2d.scene_schema import Actor,CameraKey,Scene
from rig2d.scene_layout import layout_scene

class LayoutTests(unittest.TestCase):
    def test_default_camera_and_depth(self):
        env=Environment((640,360),(),{"left":(100,180),"right":(500,180)})
        scene=Scene(env,2,(Actor("near","n.png","right",2,3),Actor("far","f.png","left",1,1)))
        camera,actors=layout_scene(scene,0,(640,360))
        self.assertEqual([a.actor_id for a in actors],["far","near"])
        self.assertEqual(actors[0].screen,(100,180))
        self.assertEqual(actors[1].scale,2)
    def test_zoom_and_invalid_time(self):
        env=Environment((640,360),(),{"center":(320,180)})
        scene=Scene(env,2,(Actor("a","a.png","center"),),(CameraKey(0,(320,180),2),))
        _,actors=layout_scene(scene,1,(640,360))
        self.assertEqual(actors[0].screen,(320,180))
        self.assertEqual(actors[0].scale,2)
        with self.assertRaises(ValueError): layout_scene(scene,3,(640,360))

if __name__=="__main__": unittest.main()
