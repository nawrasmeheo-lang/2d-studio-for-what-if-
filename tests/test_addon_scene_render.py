import unittest
from PIL import Image
from rig2d.core import Rig,Bone,Transform,Skin,Vertex
from rig2d.raster import Part
from rig2d.character import Character
from rig2d.animation import Clip
from rig2d.addon_session import AnimationSession

class SceneRenderTests(unittest.TestCase):
    def test_textured_frame(self):
        rig=Rig([Bone("root",None,Transform())])
        skin=Skin([Vertex((0,0),(("root",1),)),Vertex((8,0),(("root",1),)),Vertex((0,8),(("root",1),))],[(0,1,2)])
        texture=Image.new("RGBA",(9,9),(255,0,0,255))
        character=Character(rig,[Part(texture,skin,rig)])
        clip=Clip({},1)
        with AnimationSession() as session:
            frame=session.render_frame(character,clip,0,(16,16),quality=1,safe=False)
            self.assertEqual(frame.size,(16,16))
            self.assertGreater(frame.getchannel("A").getbbox()[2],0)
            self.assertIn("skin.deform",session.report())

if __name__=="__main__":
    unittest.main()
