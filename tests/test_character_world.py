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
            self.assertTrue((world / "asset_quality_report.json").is_file())
            quality = json.loads((world / "asset_quality_report.json").read_text(encoding="utf-8"))
            self.assertEqual(quality["asset_count"], quality["valid_count"])
            self.assertGreater(quality["asset_count"], 0)
            self.assertTrue((character_path.parent / "layers" / "head.png.asset.json").is_file())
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

    def test_environment_background_refresh_preserves_existing_props_and_layers(self):
        from rig2d.character_world import _generate_environment
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            folder_path = root / "environments" / "forest"
            folder_path.mkdir(parents=True)
            Image.new("RGBA", (640, 360), (30, 40, 50, 255)).save(folder_path / "background.png")
            original = {
                "version": 1, "size": [640, 360],
                "layers": [{"asset": "background.png", "depth": 1.0},
                           {"asset": "mist.png", "depth": 0.2}],
                "anchors": {"center": [320, 300]},
                "props": [{"id": "sword", "name": "Sword", "category": "weapons_tools",
                           "asset": "props/sword.png", "position": [200, 200],
                           "size": [80, 20], "depth": 1.0}],
            }
            (folder_path / "environment.json").write_text(json.dumps(original), encoding="utf-8")
            result = _generate_environment("forest", [], root, "openai", True)
            data = json.loads(result.read_text(encoding="utf-8"))
            self.assertEqual(data["props"], original["props"])
            with Image.open(folder_path / "background.png") as background:
                self.assertEqual(background.size, (640, 360))
            self.assertIn({"asset": "mist.png", "depth": 0.2}, data["layers"])


if __name__ == "__main__":
    unittest.main()
