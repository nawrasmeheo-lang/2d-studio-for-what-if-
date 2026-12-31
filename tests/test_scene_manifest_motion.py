import json
import tempfile
import unittest
from pathlib import Path
from rig2d.scene_manifest import load_scene

class SceneMotionManifestTests(unittest.TestCase):
    def test_motion_track_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[100,100],"layers":[],"anchors":{"floor":[50,80]}}),encoding="utf-8")
            (root/"scene.json").write_text(json.dumps({"version":1,"environment":"env.json","duration":2,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor","motion":[{"start":0,"end":2,"name":"walk","strength":1,"travel":20}]}]}),encoding="utf-8")
            scene=load_scene(root/"scene.json")
            event=scene.actors[0].motion[0]
            self.assertEqual(event.name,"walk")
            self.assertEqual(event.travel,20)
    def test_no_motion_defaults_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[10,10],"layers":[],"anchors":{"floor":[5,8]}}),encoding="utf-8")
            (root/"scene.json").write_text(json.dumps({"version":1,"environment":"env.json","duration":1,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor"}]}),encoding="utf-8")
            self.assertEqual(load_scene(root/"scene.json").actors[0].motion,())
