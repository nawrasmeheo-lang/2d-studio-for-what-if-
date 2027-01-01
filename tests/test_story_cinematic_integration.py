import json
import tempfile
import unittest
from pathlib import Path

from rig2d.story_adapter import plan_story


class StoryCinematicIntegrationTests(unittest.TestCase):
    def test_story_adapter_emits_camera_ik_attachment_and_episode_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "background.png").write_bytes(b"background")
            (root / "hero.json").write_text(json.dumps({
                "bones": [
                    {"name": "root"},
                    {"name": "right_upper_arm", "parent": "root"},
                    {"name": "right_lower_arm", "parent": "right_upper_arm"},
                    {"name": "right_hand", "parent": "right_lower_arm"},
                ]
            }), encoding="utf-8")
            (root / "sword.png").write_bytes(b"sword")
            env = root / "environment.json"
            env.write_text(json.dumps({
                "version": 1, "size": [640, 360],
                "layers": [{"asset": "background.png", "depth": 1}],
                "anchors": {"center": [320, 290]},
                "props": [{
                    "id": "iron-sword", "name": "Iron sword",
                    "category": "weapons_tools", "asset": "sword.png",
                    "position": [420, 240], "size": [80, 16],
                    "interaction": "pickup",
                }],
            }), encoding="utf-8")
            shots = [{
                "location": "forest", "duration_seconds": 4,
                "mood": "tense", "shot_type": "close-up",
                "camera_direction": "push in",
                "characters": [{
                    "name": "Ari", "action": "talk", "expression": "happy",
                    "start": [0.5, 0.8], "end": [0.55, 0.8],
                    "speech": [], "dialogue": [
                        {"text": "I found it.", "start": 0.4, "end": 1.4}
                    ],
                }],
                "prop_events": [{
                    "prop_name": "Iron sword", "action": "pickup",
                    "start": 1.0, "end": 1.2, "attachment": "Ari.right_hand",
                }],
            }]
            outputs = plan_story(
                "Ari finds a sword.", {"forest": env}, "hero.json",
                output_dir=root, planned_scenes=shots,
                character_assets={"Ari": "hero.json"},
            )
            manifest = json.loads(outputs[0].read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["camera"]), 3)
            self.assertEqual(manifest["actors"][0]["ik_events"][0]["space"], "world")
            self.assertEqual(manifest["actors"][0]["ik_events"][0]["tip"], "right_hand")
            self.assertIn("right_hand", manifest["actors"][0]["attachment_points"])
            self.assertTrue((root / "continuity_report.json").is_file())
            self.assertTrue((root / "episode_edit_plan.json").is_file())
            quality = json.loads((root / "production_quality_report.json").read_text(encoding="utf-8"))
            self.assertTrue(quality["ok"])


if __name__ == "__main__":
    unittest.main()
