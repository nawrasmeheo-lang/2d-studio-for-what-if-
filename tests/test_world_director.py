import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.world_director import direct_world_package


class WorldDirectorTests(unittest.TestCase):
    def test_world_package_becomes_scene_manifests_with_relative_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "characters" / "hero").mkdir(parents=True)
            (root / "characters" / "hero" / "character.json").write_text("{}", encoding="utf-8")
            (root / "environments" / "forest").mkdir(parents=True)
            (root / "environments" / "forest" / "background.png").write_bytes(b"fake")
            (root / "environments" / "forest" / "sword.png").write_bytes(b"sword")
            (root / "environments" / "forest" / "sword_broken.png").write_bytes(b"broken")
            env = {
                "version": 1, "size": [1536, 1024],
                "layers": [{"asset": "background.png", "depth": 1}],
                "props": [{
                    "id": "iron-sword", "name": "Iron sword",
                    "category": "weapons_tools", "asset": "sword.png",
                    "position": [700, 800], "size": [80, 14],
                    "states": {"default": "sword.png", "broken": "sword_broken.png"},
                }],
                "anchors": {"center": [768, 820], "left": [400, 820]},
            }
            (root / "environments" / "forest" / "environment.json").write_text(
                json.dumps(env), encoding="utf-8")
            plan = {
                "format": "what-if-story-plan", "version": 1,
                "story": "A hero attacks in the forest.",
                "scenes": [{
                    "id": "scene-0001", "duration_seconds": 5,
                    "location": "forest", "mood": "impact",
                    "characters": [{"name": "hero", "action": "attack",
                                    "expression": "angry", "start": [0.5, 0.8],
                                    "end": [0.5, 0.8], "speech": [], "dialogue": []}],
                    "shot_type": "action", "camera_direction": "Dynamic action framing",
                }],
                "characters": [{"name": "hero"}], "locations": ["forest"],
            }
            plan_path = root / "story-plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            roster_path = root / "character_roster.json"
            roster_path.write_text(json.dumps({
                "hero": {"asset": "characters/hero/character.json",
                         "visual_fingerprint": "locked"}
            }), encoding="utf-8")
            world_path = root / "world_manifest.json"
            world_path.write_text(json.dumps({
                "output_dir": str(root), "story_plan": str(plan_path),
                "character_roster": str(roster_path),
                "characters": {"hero": "characters/hero/character.json"},
                "environments": {"forest": "environments/forest/environment.json"},
            }), encoding="utf-8")

            with patch("rig2d.world_director.plan_story", return_value=[root / "scene.scene.json"]) as planner:
                result = direct_world_package(world_path)
            self.assertEqual(result["scene_count"], 1)
            kwargs = planner.call_args.kwargs
            self.assertEqual(kwargs["planned_scenes"][0]["location"], "forest")
            self.assertEqual(kwargs["planned_scenes"][0]["characters"][0]["action"], "attack")
            self.assertEqual(kwargs["planned_scenes"][0]["duration_seconds"], 5.0)
            self.assertIn("hero", kwargs["character_assets"])
            self.assertTrue((root / "scene_environment_forest.json").is_file())
            portable = json.loads((root / "scene_environment_forest.json").read_text(encoding="utf-8"))
            self.assertEqual(portable["props"][0]["id"], "iron-sword")
            self.assertEqual(portable["props"][0]["states"]["broken"],
                             "environments/forest/sword_broken.png")
            self.assertTrue((root / "directed_scene_manifest.json").is_file())


if __name__ == "__main__":
    unittest.main()
