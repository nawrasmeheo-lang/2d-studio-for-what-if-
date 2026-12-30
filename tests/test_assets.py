import unittest,tempfile,json
from pathlib import Path
from PIL import Image
from rig2d.assets import load_manifest
class AssetTests(unittest.TestCase):
 def test_order_and_rgba(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);Image.new("RGB",(4,4),"red").save(p/"a.png")
   (p/"rig.json").write_text(json.dumps({"version":1,"parts":[{"name":"front","texture":"a.png","z":2},{"name":"back","texture":"a.png","z":-1}]}))
   parts=load_manifest(p/"rig.json")
   self.assertEqual([x[0] for x in parts],["back","front"])
   self.assertEqual(parts[0][1].mode,"RGBA")
 def test_traversal(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"rig.json";p.write_text(json.dumps({"version":1,"parts":[{"name":"x","texture":"../secret.png"}]}))
   with self.assertRaises(ValueError):load_manifest(p)
 def test_duplicate(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);Image.new("RGBA",(2,2)).save(p/"a.png")
   (p/"rig.json").write_text(json.dumps({"version":1,"parts":[{"name":"x","texture":"a.png"},{"name":"x","texture":"a.png"}]}))
   with self.assertRaises(ValueError):load_manifest(p/"rig.json")
if __name__=="__main__":unittest.main()
