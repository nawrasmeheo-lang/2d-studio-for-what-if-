import unittest
from unittest.mock import patch
from rig2d.ai_story_director import direct_story_with_ai, MAX_SHOTS_PER_REQUEST


def shot():
    return {"background": "forest", "mood": "calm", "actors": [{
        "name": "Ari", "action": "walk", "expression": "neutral",
        "start": [0.2, 0.8], "end": [0.8, 0.8], "speech": []
    }]}


class LongFormDirectorTests(unittest.TestCase):
    @patch("rig2d.ai_story_director.generate_json")
    def test_long_story_is_generated_in_bounded_batches(self, generate):
        generate.side_effect = [
            {"scenes": [shot() for _ in range(MAX_SHOTS_PER_REQUEST)]},
            {"scenes": [shot()]},
        ]
        scenes = direct_story_with_ai("A long fantasy adventure.", 4,
                                      provider="openai", target_shots=21)
        self.assertEqual(len(scenes), 21)
        self.assertEqual(generate.call_count, 2)
        self.assertIn("exactly 20", generate.call_args_list[0].args[0].lower())
        self.assertIn("continuity from previous shots", generate.call_args_list[1].args[0].lower())
        self.assertIn("exactly 1", generate.call_args_list[1].args[0].lower())


    @patch("rig2d.ai_story_director.generate_json")
    def test_accepts_multiple_named_characters_with_independent_dialogue(self, generate):
        item = shot()
        item["actors"].append({
            "name": "Mira", "action": "idle", "expression": "angry",
            "start": [0.8, 0.8], "end": [0.8, 0.8],
            "speech": [[1, 2, 0.7]], "dialogue": [{"text": "Wait!", "start": 1, "end": 2}],
        })
        generate.return_value = {"scenes": [item]}
        scenes = direct_story_with_ai("Ari meets Mira.", seconds=4, provider="openai")
        self.assertEqual([actor["name"] for actor in scenes[0]["actors"]], ["Ari", "Mira"])
        self.assertEqual(scenes[0]["actors"][1]["speech"], [[1, 2, 0.7]])
        self.assertEqual(scenes[0]["actors"][1]["dialogue"][0]["text"], "Wait!")

    @patch("rig2d.ai_story_director.generate_json")
    def test_rejects_batch_with_wrong_number_of_shots(self, generate):
        generate.return_value = {"scenes": [shot()]}
        with self.assertRaisesRegex(ValueError, "exactly 2 shots"):
            direct_story_with_ai("Story", target_shots=2)

    @patch("rig2d.ai_story_director.generate_json")
    def test_rejects_invalid_speech_timing(self, generate):
        item = shot()
        item["actors"][0]["speech"] = [[3, 5, 0.5]]
        generate.return_value = {"scenes": [item]}
        with self.assertRaisesRegex(ValueError, "speech timing"):
            direct_story_with_ai("Story", seconds=4)


if __name__ == "__main__":
    unittest.main()