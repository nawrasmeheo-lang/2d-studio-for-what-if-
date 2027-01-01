import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

from rig2d.story_plan import create_story_plan, save_story_plan
from rig2d.character_world import generate_character_world
from rig2d.character import load_character


class CharacterWorldWorkflowTests(unittest.TestCase):
    def _mock_image(self, prompt, output, **kwargs):
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        transparent = kwargs.get("transparent_background", False)
        image = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0) if transparent else (30, 50, 70, 255))
        if transparent:
            ImageDraw.Draw(image).rectangle((350, 250, 680, 850), fill=(210, 120, 80, 255))
        image.save(target, format="PNG")
        return target

    def _mock_briefs(self, prompt, **kwargs):
        return {"characters": [{
            "name": "hero", "description": "A young explorer with a red scarf.",
            "visual_style": "clean cinematic 2D animation", "age_range": "young adult",
            "body_type": "slim athletic", "costume": "blue coat and red scarf",
            "palette": ["blue", "red", "sand"],
            "distinguishing_features": ["red scarf"], "avoid": ["text", "watermark"],
        }]}

    @patch("rig2d.character_world.generate_environment_props")
    @patch("rig2d.character_world.generate_image")
    @patch("rig2d.character_world.generate_json")
    def test_generates_importable_character_and_environment_packages(self, briefs, images, props):
        briefs.side_effect = self._mock_briefs
        images.side_effect = self._mock_image
        props.return_value = {"props": [{"id": "sample"}], "blueprints": []}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan_path = save_story_plan(
                create_story_plan("A hero walks through the forest. The hero discovers a city."),
                root / "story-plan.json",
            )
            result = generate_character_world(plan_path, root / "world", provider="openai")
            world = Path(result["output_dir"])
            character_path = world / result["characters"]["hero"]
            self.assertTrue(character_path.is_file())
            actor = load_character(character_path)
            self.assertEqual(len(actor.parts), 20)
            self.assertTrue((world / "character_roster.json").is_file())
            self.assertTrue((world / "world_manifest.json").is_file())
            self.assertTrue((world / "characters" / "hero" / "visual_style_reference.txt").is_file())
            for location, relative in result["environments"].items():
                env_path = world / relative
                data = json.loads(env_path.read_text(encoding="utf-8"))
                self.assertEqual(data["version"], 1)
                self.assertTrue((env_path.parent / data["layers"][0]["asset"]).is_file())
            self.assertGreaterEqual(images.call_count, 19)
            self.assertEqual(result["provider"], "openai")
            self.assertEqual(set(result["environment_props"]), set(result["environments"]))
            self.assertEqual(props.call_count, len(result["environments"]))

    @patch("rig2d.character_world.generate_environment_props")
    @patch("rig2d.character_world.generate_image")
    @patch("rig2d.character_world.generate_json")
    def test_resume_skips_valid_generated_pngs_and_cached_briefs(self, briefs, images, props):
        briefs.side_effect = self._mock_briefs
        images.side_effect = self._mock_image
        props.return_value = {"props": [], "blueprints": []}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            plan_path = save_story_plan(create_story_plan("A hero waits in the forest."),
                                        root / "story-plan.json")
            first = generate_character_world(plan_path, root / "world", provider="openai")
            calls = images.call_count
            self.assertGreater(calls, 0)
            second = generate_character_world(plan_path, root / "world", provider="openai")
            self.assertEqual(images.call_count, calls)
            self.assertEqual(first["characters"], second["characters"])
            briefs.assert_called_once()


if __name__ == "__main__":
    unittest.main()
