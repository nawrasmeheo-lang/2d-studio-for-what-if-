import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from produce_story import MAX_SHOT_SECONDS, _retime_manifest, produce_story


class LongFormDurationTests(unittest.TestCase):
    def test_retime_scales_actor_events_and_camera(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "shot.scene.json"
            path.write_text(json.dumps({
                "duration": 4,
                "actors": [{"motion": [{"start": 0.5, "end": 3.5}],
                           "face_events": [{"start": 1, "end": 2}]}],
                "camera": [{"time": 0}, {"time": 4}],
            }), encoding="utf-8")
            _retime_manifest(path, 8)
            result = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(result["duration"], 8)
            self.assertEqual(result["actors"][0]["motion"][0], {"start": 1.0, "end": 7.0})
            self.assertEqual(result["actors"][0]["face_events"][0], {"start": 2.0, "end": 4.0})
            self.assertEqual(result["camera"][-1]["time"], 8.0)
            self.assertTrue(result["metadata"]["duration_adjusted"])

    @patch("produce_story.produce_manifest")
    @patch("produce_story.plan_story")
    def test_rejects_too_few_story_beats_for_target_runtime(self, plan, render):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            story = root / "story.txt"
            story.write_text("A story.", encoding="utf-8")
            env = root / "environment.json"
            env.write_text("{}", encoding="utf-8")
            plan.return_value = [root / "one.scene.json"]
            with self.assertRaisesRegex(ValueError, "too few shots"):
                produce_story(story, env, "hero.json", root / "episode.mp4",
                              target_duration_seconds=MAX_SHOT_SECONDS + 1, ai_provider="openai")
            plan.assert_called_once()\n            self.assertEqual(plan.call_args.kwargs["target_shots"], 2)\n            render.assert_not_called()


if __name__ == "__main__":
    unittest.main()