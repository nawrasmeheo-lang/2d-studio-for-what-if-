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
    def test_face_events_are_loaded_from_scene_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[100,100],"layers":[],"anchors":{"floor":[50,80]}}),encoding="utf-8")
            (root/"scene.json").write_text(json.dumps({"version":1,"environment":"env.json","duration":2,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor","face_events":[{"start":0.2,"end":1.5,"expression":"happy","priority":2}]}]}),encoding="utf-8")
            event=load_scene(root/"scene.json").actors[0].face_events[0]
            self.assertEqual(event.expression,"happy")
            self.assertEqual(event.priority,2)

    def test_secondary_chain_bindings_load_for_hair_and_cloth_follow_through(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[100,100],"layers":[],"anchors":{"floor":[50,80]}}),encoding="utf-8")
            chain={"root":"head","bones":["hair_1","hair_2"],"lengths":[12,9],"direction":[0,1],"frequency":8,"damping":0.72}
            scene_data={"version":1,"environment":"env.json","duration":2,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor","chain_bindings":[chain]}]}
            (root/"scene.json").write_text(json.dumps(scene_data),encoding="utf-8")
            binding=load_scene(root/"scene.json").actors[0].chain_bindings[0]
            self.assertEqual(binding.root,"head")
            self.assertEqual(binding.bones,("hair_1","hair_2"))
            self.assertEqual(binding.lengths,(12,9))
            self.assertEqual(binding.frequency,8)
            self.assertAlmostEqual(binding.damping,.72)

    def test_scene_rejects_motion_outside_duration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[10,10],"layers":[],"anchors":{"floor":[5,8]}}),encoding="utf-8")
            data={"version":1,"environment":"env.json","duration":1,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor","motion":[{"start":0,"end":2,"name":"walk"}]}]}
            (root/"scene.json").write_text(json.dumps(data),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"outside scene duration"):
                load_scene(root/"scene.json")

    def test_viseme_cues_load_from_scene_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[100,100],"layers":[],"anchors":{"floor":[50,80]}}),encoding="utf-8")
            cue={"start":0.2,"end":0.35,"shape":"AA"}
            data={"version":1,"environment":"env.json","duration":1,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor","phonemes":[cue]}]}
            (root/"scene.json").write_text(json.dumps(data),encoding="utf-8")
            actor=load_scene(root/"scene.json").actors[0]
            self.assertEqual(actor.phonemes[0]["shape"],"AA")
            self.assertEqual(actor.phonemes[0]["start"],0.2)

    def test_ik_events_and_named_attachment_points_load_from_scene_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[100,100],"layers":[],"anchors":{"floor":[50,80]}}),encoding="utf-8")
            data={"version":1,"environment":"env.json","duration":2,"actors":[{
                "id":"hero","character_name":"Ari","asset":"hero.json","anchor":"floor",
                "ik_events":[{"start":0.2,"end":1.2,"root":"right_upper_arm",
                              "mid":"right_lower_arm","tip":"right_hand",
                              "target":[60,40],"space":"world"}],
                "attachment_points":{"right_hand":{"bone":"right_hand","offset":[2,0]}}
            }]}
            (root/"scene.json").write_text(json.dumps(data),encoding="utf-8")
            actor=load_scene(root/"scene.json").actors[0]
            self.assertEqual(actor.character_name,"Ari")
            self.assertEqual(actor.ik_events[0].space,"world")
            self.assertEqual(actor.attachment_points["right_hand"],("right_hand",(2,0)))

    def test_no_motion_defaults_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"env.json").write_text(json.dumps({"version":1,"size":[10,10],"layers":[],"anchors":{"floor":[5,8]}}),encoding="utf-8")
            (root/"scene.json").write_text(json.dumps({"version":1,"environment":"env.json","duration":1,"actors":[{"id":"hero","asset":"hero.json","anchor":"floor"}]}),encoding="utf-8")
            actor=load_scene(root/"scene.json").actors[0]
            self.assertEqual(actor.motion,())
            self.assertEqual(actor.face_events,())
