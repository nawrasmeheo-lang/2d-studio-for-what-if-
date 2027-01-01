import unittest
from PIL import Image, ImageDraw
from rig2d.core import Bone, Rig, Transform, Vertex
from rig2d.character import Character
from rig2d.raster import Part
from rig2d.auto_mesh import grid_skin
from rig2d.playback import PerformancePlayer, _sample_viseme

class VisemeRenderTests(unittest.TestCase):
    def test_viseme_crossfade_is_smooth_and_does_not_bridge_silence(self):
        cues = (
            {"start": 0.0, "end": 0.20, "shape": "M"},
            {"start": 0.20, "end": 0.40, "shape": "AA"},
            {"start": 0.55, "end": 0.75, "shape": "UW"},
        )
        starts = tuple(cue["start"] for cue in cues)
        before = _sample_viseme(0.185, cues, starts)
        middle = _sample_viseme(0.20, cues, starts)
        after = _sample_viseme(0.215, cues, starts)
        self.assertEqual(before[0:2], ("M", "AA"))
        self.assertLess(before[2], middle[2])
        self.assertLess(middle[2], after[2])
        self.assertIsNone(_sample_viseme(0.49, cues, starts))
        self.assertEqual(_sample_viseme(0.60, cues, starts), "UW")

    def test_character_renders_intermediate_crossfade_pose(self):
        image = Image.new("RGBA", (128, 160), (0, 0, 0, 0))
        ImageDraw.Draw(image).ellipse((35, 15, 93, 75), fill=(220, 180, 140, 255))
        rig = Rig([Bone("root", None, Transform(64, 100)),
                   Bone("torso", "root", Transform()),
                   Bone("head", "torso", Transform(0, -70))])
        skin = grid_skin(image, rig, step=8, threshold=0, limit=1)
        skin.vertices = [Vertex(v.point, (("head", 1.0),)) for v in skin.vertices]
        character = Character(rig, [Part(image, skin, rig, 0, True, 1.0, "head")],
                              {"head_center": [64, 40]})
        closed = character.render({}, (128, 160), safe=True, viseme="M")
        opened = character.render({}, (128, 160), safe=True, viseme="AA")
        blended = character.render({}, (128, 160), safe=True,
                                   viseme=("M", "AA", 0.5))
        self.assertNotEqual(closed.tobytes(), opened.tobytes())
        self.assertNotEqual(blended.tobytes(), closed.tobytes())
        self.assertNotEqual(blended.tobytes(), opened.tobytes())

    def test_viseme_changes_pixels_and_follows_head_bone(self):
        image=Image.new("RGBA",(128,160),(0,0,0,0))
        ImageDraw.Draw(image).ellipse((35,15,93,75),fill=(220,180,140,255))
        rig=Rig([Bone("root",None,Transform(64,100)),
                 Bone("torso","root",Transform()),
                 Bone("head","torso",Transform(0,-70))])
        skin=grid_skin(image,rig,step=8,threshold=0,limit=1)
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
