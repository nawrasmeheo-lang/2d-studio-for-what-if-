import json, tempfile, unittest
from pathlib import Path
from PIL import Image, ImageDraw
from rig2d.character import load_character
from rig2d.core import Transform

class CharacterAssetTests(unittest.TestCase):
    def fixture(self,root):
        image=Image.new("RGBA",(32,32))
        ImageDraw.Draw(image).rectangle((4,4,20,12),fill="white")
        image.save(root/"body.png")
        return {"version":1,"bones":[{"name":"root","rest":{"x":4,"y":4}},{"name":"arm","parent":"root","rest":{"x":12}}],"parts":[{"name":"body","texture":"body.png","step":4}]}
    def test_load_and_render(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); data=self.fixture(root)
            path=root/"character.json";path.write_text(json.dumps(data))
            c=load_character(path)
            self.assertEqual(len(c.parts),1)
            rest=c.render({},(32,32),1)
            self.assertGreater(rest.getpixel((10,8))[3],0)
            moved=c.render({"root":Transform(8,4)},(32,32),1)
            self.assertEqual(rest.getpixel((4,8))[3],255)
            self.assertEqual(moved.getpixel((4,8))[3],0)
    def test_automatic_render(self):
        from rig2d.motion_controller import MotionEvent
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.fixture(root)
            path=root/'character.json';path.write_text(json.dumps(data))
            c=load_character(path)
            image=c.render_motion(.25,(32,32),[MotionEvent(0,1,'jump')],quality=1)
            self.assertEqual(image.size,(32,32))
            self.assertIsNotNone(image.getbbox())
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.fixture(root)
            data["parts"][0]["texture"]="../outside.png"
            path=root/"character.json";path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_character(path)
    def test_duplicate_part(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.fixture(root)
            data["parts"].append(data["parts"][0])
            path=root/"character.json";path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_character(path)

if __name__=="__main__":unittest.main()
