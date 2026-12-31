import json
import tempfile
import unittest
from pathlib import Path

from rig2d.story_adapter import plan_story


class StoryAdapterTests(unittest.TestCase):
    def test_story_writes_timed_scene_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "background.png").write_bytes(b"placeholder")
            (root / "hero.json").write_text("{}", encoding="utf-8")
            (root / "environment.json").write_text(json.dumps({
                "version": 1,
                "size": [1280, 720],
                "layers": [{"asset": "background.png", "depth": 1}],
                "anchors": {"center": [640, 600]},
            }), encoding="utf-8")
            files = plan_story(
                "Hero runs in the forest.",
                {"default": root / "environment.json"},
                "hero.json",
            )
            self.assertEqual(len(files), 1)
            data = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertEqual(data["actors"][0]["motion"][0]["name"], "run")
            self.assertAlmostEqual(data["actors"][0]["motion"][0]["travel"], 448.0)
            self.assertEqual(data["metadata"]["source"], "story_adapter")

    def test_rejects_character_path_outside_asset_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "environment.json").write_text(json.dumps({
                "version": 1, "size": [10, 10], "layers": [],
                "anchors": {"center": [5, 5]},
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                plan_story("Hero walks.", {"default": root / "environment.json"},
                           "../outside.json")


if __name__ == "__main__":
    unittest.main()
