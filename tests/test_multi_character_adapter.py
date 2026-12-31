import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.story_adapter import plan_story
from rig2d.scene_manifest import load_scene


class MultiCharacterAdapterTests(unittest.TestCase):
    @patch("rig2d.story_adapter.direct_story_with_ai")
    def test_multiple_named_characters_get_independent_assets_and_events(self, director):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "environment.json").write_text(json.dumps({
                "version": 1, "size": [640, 360], "layers": [],
                "anchors": {"left": [64, 288], "center": [320, 288], "right": [576, 180]}
            }), encoding="utf-8")
            for filename in ("hero.json", "mage.json", "dragon.json"):
                (root / filename).write_text("{}", encoding="utf-8")
            director.return_value = [{
                "background": "forest", "mood": "tense",
                "actors": [
                    {"name": "Ari", "action": "run", "expression": "scared",
                     "start": (0.1, 0.8), "end": (0.4, 0.8), "speech": [[0.5, 1.5, 0.8]],\n                     "dialogue": [{"text": "Run!", "start": 0.5, "end": 1.5}]},
                    {"name": "Mira", "action": "idle", "expression": "angry",
                     "start": (0.7, 0.8), "end": (0.7, 0.8), "speech": []},
                    {"name": "Dragon", "action": "attack", "expression": "angry",
                     "start": (0.9, 0.5), "end": (0.8, 0.5), "speech": []},
                ]
            }]
            outputs = plan_story(
                "Ari and Mira face the Dragon.",
                {"default": root / "environment.json"},
                "hero.json", ai_provider="openai",
                character_assets={"Ari": "mage.json", "Mira": "hero.json", "Dragon": "dragon.json"},
            )
            scene = load_scene(outputs[0])
            self.assertEqual([actor.id for actor in scene.actors],
                             ["ari_1", "mira_2", "dragon_3"])
            self.assertEqual([actor.asset for actor in scene.actors],
                             ["mage.json", "hero.json", "dragon.json"])
            self.assertEqual([actor.anchor for actor in scene.actors], ["left", "center", "right"])
            self.assertEqual(len(scene.actors[0].motion), 1)
            self.assertEqual(scene.actors[0].face_events[0].expression, "scared")
            data = json.loads(outputs[0].read_text(encoding="utf-8"))
            self.assertEqual(data["metadata"]["characters"], ["Ari", "Mira", "Dragon"])
            self.assertEqual(data["metadata"]["dialogue"][0]["character"], "Ari")\n            self.assertEqual(data["metadata"]["dialogue"][0]["lines"][0]["text"], "Run!")


if __name__ == "__main__":
    unittest.main()
