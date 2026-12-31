import json
import tempfile
import unittest
from pathlib import Path

from rig2d.story_adapter import plan_story
from rig2d.scene_manifest import load_scene


class StoryAdapterTests(unittest.TestCase):
    def test_story_becomes_loadable_scene_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "background.png").write_bytes(b"placeholder")
            (root / "hero.json").write_text("{}", encoding="utf-8")
            env = {"version": 1, "size": [1280, 720],
                   "layers": [{"asset": "background.png", "depth": 1}],
                   "anchors": {"center": [640, 600]}}
            (root / "environment.json").write_text(json.dumps(env), encoding="utf-8")
            files = plan_story(
                "البطل يركض في الغابة. ثم يقفز فوق الحاجز!",
                {"default": root / "environment.json", "forest": root / "environment.json"},
                "hero.json",
            )
            self.assertEqual(len(files), 2)
            first = load_scene(files[0])
            self.assertEqual(first.actors[0].motion[0].name, "run")
            self.assertAlmostEqual(first.actors[0].motion[0].travel, 448.0)
            second = load_scene(files[1])
            self.assertEqual(second.actors[0].motion[0].name, "jump")
            metadata = json.loads(files[0].read_text(encoding="utf-8"))["metadata"]
            self.assertEqual(metadata["source"], "story_adapter")

    def test_rejects_unsafe_character_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "environment.json").write_text(json.dumps({
                "version": 1, "size": [10, 10], "layers": [],
                "anchors": {"center": [5, 5]},
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                plan_story("hero in forest", {"default": root / "environment.json"},
                           "../outside.json")


if __name__ == "__main__":
    unittest.main()
