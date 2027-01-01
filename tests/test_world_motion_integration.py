import json
import tempfile
import unittest
from pathlib import Path

from rig2d.scene_manifest import load_scene
from rig2d.world_director import direct_world_package


class WorldToRigMotionIntegrationTests(unittest.TestCase):
    def test_world_package_emits_renderable_action_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            hero = root / "characters" / "hero"
            hero.mkdir(parents=True)
            (hero / "character.json").write_text('{"version":1}', encoding="utf-8")
            environment_dir = root / "environments" / "forest"
            environment_dir.mkdir(parents=True)
            (environment_dir / "background.png").write_bytes(b"mock-image")
            (environment_dir / "environment.json").write_text(json.dumps({
                "version": 1, "size": [640, 360],
                "layers": [{"asset": "background.png", "depth": 1}],
                "anchors": {"center": [320, 300]},
            }), encoding="utf-8")
            plan = {
                "format": "what-if-story-plan", "version": 1,
                "story": "The hero attacks.",
                "scenes": [{
                    "id": "scene-0001", "duration_seconds": 3.5,
                    "location": "forest", "mood": "impact",
                    "characters": [{
                        "name": "hero", "action": "attack", "expression": "angry",
                        "start": [0.5, 0.8], "end": [0.5, 0.8],
                        "speech": [], "dialogue": [],
                    }],
                    "shot_type": "action",
                    "camera_direction": "Keep the impact readable.",
                }],
            }
            plan_path = root / "story-plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            asset = "characters/hero/character.json"
            roster_path = root / "character_roster.json"
            roster_path.write_text(json.dumps({
                "hero": {"asset": asset}
            }), encoding="utf-8")
            world_path = root / "world_manifest.json"
            world_path.write_text(json.dumps({
                "output_dir": str(root), "story_plan": str(plan_path),
                "character_roster": str(roster_path),
                "environments": {"forest": "environments/forest/environment.json"},
            }), encoding="utf-8")

            result = direct_world_package(world_path)
            self.assertEqual(result["scene_count"], 1)
            scene = load_scene(result["scene_manifests"][0])
            self.assertEqual(scene.duration, 3.5)
            self.assertEqual(scene.actors[0].motion[0].name, "attack")
            self.assertEqual(scene.actors[0].face_events[0].expression, "angry")
            self.assertEqual(scene.metadata["shot_type"], "action")
            self.assertIn("visual_fingerprint",
                          scene.metadata["character_identities"]["hero"])


if __name__ == "__main__":
    unittest.main()
