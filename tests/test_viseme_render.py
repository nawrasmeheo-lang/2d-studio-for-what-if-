import unittest
from PIL import Image, ImageDraw
from rig2d.core import Bone, Rig, Transform, Vertex
from rig2d.character import Character
from rig2d.raster import Part
from rig2d.auto_mesh import grid_skin
from rig2d.playback import PerformancePlayer

class VisemeRenderTests(unittest.TestCase):
    def test_viseme_changes_pixels_and_follows_head_bone(self):
        image=Image.new("RGBA",(128,160),(0,0,0,0))
        ImageDraw.Draw(image).ellipse((35,15,93,75),fill=(220,180,140,255))
        rig=Rig([Bone("root",None,Transform(64,100)),
                 Bone("torso","root",Transform()),
                 Bone("head","torso",Transform(0,-70))])
        skin=grid_skin(image,rig,step=8,threshold=0,max_weights=1)
        skin.vertices=[Vertex(v.point,(("head",1.),)) for v in skin.vertices]
        character=Character(rig,[Part(image,skin,rig,0,True,1.,"head")],
                            {"head_center":[64,40]})
        closed=character.render({},(128,160),safe=True,viseme="M")
        opened=character.render({},(128,160),safe=True,viseme="AA")
        self.assertNotEqual(closed.tobytes(),opened.tobytes())
        moved=character.render({"head":Transform(0,-70,.2)},(128,160),safe=True,viseme="AA")
        self.assertNotEqual(opened.tobytes(),moved.tobytes())
        player=PerformancePlayer(character,phonemes=(
            {"start":0.0,"end":0.25,"shape":"M"},
            {"start":0.25,"end":0.75,"shape":"AA"},
        ))
        player_closed=player.frame(.1,(128,160),safe=True)
        player_open=player.frame(.5,(128,160),safe=True)
        self.assertNotEqual(player_closed.tobytes(),player_open.tobytes())

if __name__=="__main__":
    unittest.main()
