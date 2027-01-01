import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.story_plan import (
    create_story_plan, load_story_plan, plan_story_only, save_story_plan,
)


class StoryOnlyPlanTests(unittest.TestCase):
    def test_offline_story_only_plan_needs_no_assets(self):
        plan = create_story_plan("يمشي البطل في الغابة. ثم يركض نحو المدينة.")
        self.assertEqual(plan["provider"], "offline")
        self.assertEqual(plan["summary"]["scene_count"], 2)
        self.assertEqual(plan["summary"]["character_count"], 1)
        self.assertEqual(set(plan["locations"]), {"forest", "city"})
        self.assertIn("visual_prompt", plan["scenes"][0])
        self.assertEqual(plan["summary"]["chapter_count"], 1)
        self.assertIn(plan["scenes"][0]["shot_type"], {"wide", "close-up", "action"})
        self.assertEqual(plan["scenes"][0]["chapter_id"], plan["chapters"][0]["id"])

    @patch("rig2d.story_plan.direct_story_with_ai")
    def test_ai_plan_requests_one_shot_per_story_beat(self, director):
        director.return_value = [{
            "background": "forest", "duration": 4, "mood": "tense",
            "actors": [{"name": "Ari", "action": "walk", "expression": "scared",
                        "start": (0.2, 0.8), "end": (0.8, 0.8),
                        "speech": [], "dialogue": [{"text": "Hello", "start": 0, "end": 2}]}],
            "prop_events": [{"prop_name": "Iron sword", "action": "pickup", "start": 1, "end": 1.2, "attachment": "Ari.right_hand"}],
        }, {
            "background": "city", "duration": 4, "mood": "calm",
            "actors": [{"name": "Mira", "action": "idle", "expression": "neutral",
                        "start": (0.5, 0.8), "end": (0.5, 0.8),
                        "speech": [], "dialogue": []}],
        }]
        plan = create_story_plan("Ari enters. Mira answers.", provider="gemini")
        director.assert_called_once()
        self.assertEqual(director.call_args.kwargs["target_shots"], 2)
        self.assertEqual(plan["summary"]["character_count"], 2)
        self.assertEqual(plan["scenes"][0]["prop_events"][0]["prop_name"], "Iron sword")

    def test_save_and_load_validated_json(self):
        plan = create_story_plan("A hero walks through the forest.")
        with tempfile.TemporaryDirectory() as folder:
            path = save_story_plan(plan, Path(folder) / "plan.json")
            loaded = load_story_plan(path)
            self.assertEqual(loaded["summary"]["scene_count"], 1)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["format"],
                             "what-if-story-plan")

    @patch("rig2d.story_plan.direct_story_with_ai")
    def test_resume_reuses_matching_checkpoint(self, director):
        director.return_value = [{
            "background": "forest", "duration": 4, "mood": "calm",
            "actors": [{"name": "hero", "action": "idle", "expression": "neutral"}],
        }]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plan.json"
            first = plan_story_only("A hero waits.", path, provider="gemini")
            self.assertFalse(first["checkpoint"]["resumed"])
            second = plan_story_only("A hero waits.", path, provider="gemini")
            self.assertTrue(second["checkpoint"]["resumed"])
            director.assert_called_once()

    def test_empty_story_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            create_story_plan("   ")


if __name__ == "__main__":
    unittest.main()
