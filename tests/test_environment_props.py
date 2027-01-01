import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

from rig2d.environment_props import generate_environment_props


class EnvironmentPropsTests(unittest.TestCase):
    def _image(self, prompt, output, **kwargs):
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        image = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        ImageDraw.Draw(image).rectangle((70, 50, 190, 220), fill=(180, 130, 70, 255))
        image.save(target, format="PNG")
        return target

    def _plan(self, prompt, **kwargs):
        return {"props": [
            {"name": "Iron sword", "category": "weapons_tools",
             "description": "A worn iron sword with a leather grip.",
             "x": 0.72, "y": 0.7, "width": 0.2, "depth": 1.5},
            {"name": "Wooden table", "category": "furniture",
             "description": "A sturdy old wooden table.",
             "x": 0.4, "y": 0.75, "width": 0.3, "depth": 1.7},
        ]}

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_generates_transparent_full_canvas_layers_and_updates_manifest(self, planner, images):
        planner.side_effect = self._plan
        images.side_effect = self._image
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "background.png").write_bytes(b"background")
            path = root / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360],
                                        "layers": [{"asset": "background.png", "depth": 1.0}],
                                        "anchors": {"center": [320, 300]}}), encoding="utf-8")
            result = generate_environment_props(path, "A blacksmith's workshop.", provider="openai")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(len(result["props"]), 2)
            self.assertEqual(len(data["layers"]), 3)
            for item in result["props"]:
                image_path = root / item["asset"]
                with Image.open(image_path) as image:
                    self.assertEqual(image.size, (640, 360))
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(image.getchannel("A").getextrema()[0], 0)
            self.assertEqual(data["layers"][0]["asset"], "background.png")

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_resume_reuses_matching_generated_props(self, planner, images):
        planner.side_effect = self._plan
        images.side_effect = self._image
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360],
                                        "layers": [{"asset": "background.png", "depth": 1.0}]}), encoding="utf-8")
            first = generate_environment_props(path, "A kitchen.", provider="openai")
            image_calls = images.call_count
            second = generate_environment_props(path, "A kitchen.", provider="openai")
            self.assertFalse(first["reused"])
            self.assertTrue(second["reused"])
            self.assertEqual(images.call_count, image_calls)
            planner.assert_called_once()

    def test_rejects_empty_context(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360], "layers": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_environment_props(path, "")


if __name__ == "__main__":
    unittest.main()
