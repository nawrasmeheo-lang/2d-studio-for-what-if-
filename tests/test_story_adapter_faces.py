import json
import tempfile
import unittest
from pathlib import Path

from rig2d.story_adapter import plan_story
from rig2d.scene_manifest import load_scene


class StoryAdapterFaceTests(unittest.TestCase):
    def test_story_emotion_becomes_timed_face_event(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "environment.json").write_text(json.dumps({
                "version": 1, "size": [320, 180], "layers": [],
                "anchors": {"center": [160, 90]}
            }), encoding="utf-8")
            (root / "hero.json").write_text("{}", encoding="utf-8")
            outputs = plan_story(
                "ابتسم البطل في الغابة.",
                {"default": root / "environment.json"},
                "hero.json",
                seconds_per_scene=5.0,
            )
            scene = load_scene(outputs[0])
            event = scene.actors[0].face_events[0]
            self.assertEqual(event.expression, "happy")
            self.assertAlmostEqual(event.start, 0.6)
            self.assertAlmostEqual(event.end, 4.4)

    def test_neutral_story_does_not_create_redundant_face_event(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "environment.json").write_text(json.dumps({
                "version": 1, "size": [320, 180], "layers": [],
                "anchors": {"center": [160, 90]}
            }), encoding="utf-8")
            (root / "hero.json").write_text("{}", encoding="utf-8")
            outputs = plan_story(
                "وقف البطل في الغابة.",
                {"default": root / "environment.json"},
                "hero.json",
            )
            scene = load_scene(outputs[0])
            self.assertEqual(scene.actors[0].face_events, ())


if __name__ == "__main__":
    unittest.main()
