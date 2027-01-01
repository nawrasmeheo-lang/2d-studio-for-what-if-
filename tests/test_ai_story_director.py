import unittest
from unittest.mock import patch
from rig2d.ai_story_director import direct_story_with_ai


class AIStoryDirectorTests(unittest.TestCase):
    @patch("rig2d.ai_story_director.generate_json")
    def test_converts_valid_ai_scene(self, generate):
        generate.return_value = {"scenes": [{"background": "forest", "mood": "tense",
            "actors": [{"action": "run", "expression": "scared",
                        "start": [0.2, 0.8], "end": [0.8, 0.8]}]}]}
        result = direct_story_with_ai("The hero runs.", 4, provider="gemini")
        self.assertEqual(result[0]["background"], "forest")
        self.assertEqual(result[0]["actors"][0]["action"], "run")
        self.assertEqual(result[0]["actors"][0]["expression"], "scared")
        self.assertEqual(generate.call_args.kwargs["provider"], "gemini")

    @patch("rig2d.ai_story_director.generate_json")
    def test_rejects_unsafe_background(self, generate):
        generate.return_value = {"scenes": [{"background": "../../tmp", "actors": [{}]}]}
        with self.assertRaisesRegex(ValueError, "unsupported background"):
            direct_story_with_ai("Story")

    @patch("rig2d.ai_story_director.generate_json")
    def test_rejects_out_of_range_positions(self, generate):
        generate.return_value = {"scenes": [{"background": "city",
            "actors": [{"start": [4, 0], "end": [0, 1]}]}]}
        with self.assertRaisesRegex(ValueError, "normalized"):
            direct_story_with_ai("Story")

    @patch("rig2d.ai_story_director.generate_json")
    def test_preserves_valid_story_prop_interaction_events(self, generate):
        generate.return_value = {"scenes": [{
            "background": "city", "mood": "tense", "actors": [{"name": "hero"}],
            "prop_events": [{"prop_name": "Iron sword", "action": "pickup",
                             "start": 1.0, "end": 1.4,
                             "attachment": "hero.right_hand"}],
        }]}
        scene = direct_story_with_ai("The hero picks up an iron sword.", 4)[0]
        self.assertEqual(scene["prop_events"][0]["prop_name"], "Iron sword")
        self.assertEqual(scene["prop_events"][0]["action"], "pickup")

    @patch("rig2d.ai_story_director.generate_json")
    def test_rejects_invalid_prop_event_timing(self, generate):
        generate.return_value = {"scenes": [{
            "background": "city", "actors": [{"name": "hero"}],
            "prop_events": [{"prop_name": "Door", "action": "open",
                             "start": 3.0, "end": 5.0}],
        }]}
        with self.assertRaisesRegex(ValueError, "prop event timing"):
            direct_story_with_ai("The hero opens a door.", 4)


if __name__ == "__main__":
    unittest.main()
