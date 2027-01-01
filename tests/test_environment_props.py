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
             "x": 0.72, "y": 0.7, "width": 0.2, "depth": 1.5,
             "interaction": "pickup", "tags": ["weapon", "iron"],
             "attachment_points": {"right_hand": [0.8, 0.5]}},
            {"name": "Wooden table", "category": "furniture",
             "description": "A sturdy old wooden table.",
             "x": 0.4, "y": 0.75, "width": 0.3, "depth": 1.7,
             "interaction": "use", "tags": ["wood"]},
        ], "blueprints": []}

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_generates_standalone_transparent_assets_and_typed_manifest(self, planner, images):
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
            self.assertEqual(len(data["layers"]), 1)
            self.assertEqual(data["props"][0]["interaction"], "pickup")
            self.assertEqual(data["props"][0]["attachment_points"]["right_hand"], [0.8, 0.5])
            for item in result["props"]:
                image_path = root / item["asset"]
                with Image.open(image_path) as image:
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(image.getchannel("A").getextrema()[0], 0)
                    self.assertLess(image.width, 640)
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

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_building_mode_persists_validated_house_blueprint(self, planner, images):
        def building_plan(prompt, **kwargs):
            return {
                "props": [
                    {"name": "Stone foundation", "category": "architecture",
                     "description": "Stone foundation segment.", "x": 0.5, "y": 0.8,
                     "width": 0.2, "depth": 0.2, "interaction": "buildable"},
                    {"name": "Wood wall", "category": "architecture",
                     "description": "Timber wall panel.", "x": 0.5, "y": 0.5,
                     "width": 0.2, "depth": 1.0, "interaction": "buildable"},
                ],
                "blueprints": [{
                    "id": "small_cabin", "name": "Small cabin", "grid_size": 16,
                    "materials": {"stone": 4, "wood": 8},
                    "parts": [
                        {"id": "foundation", "prop_id": "stone-foundation",
                         "position": [320, 300], "size": [128, 32], "depth": 0.2,
                         "requires": [], "materials": {"stone": 4}},
                        {"id": "wall", "prop_id": "wood-wall",
                         "position": [320, 220], "size": [128, 128], "depth": 1.0,
                         "requires": ["foundation"], "materials": {"wood": 8}},
                    ],
                }],
            }
        planner.side_effect = building_plan
        images.side_effect = self._image
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360], "layers": []}), encoding="utf-8")
            result = generate_environment_props(path, "Build a small cabin.", provider="openai", mode="building")
            blueprint_data = json.loads((root / "blueprints.json").read_text(encoding="utf-8"))
            self.assertEqual(result["blueprints"][0]["id"], "small_cabin")
            self.assertEqual(blueprint_data["blueprints"][0]["parts"][1]["requires"], ["foundation"])
            self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))["props"]), 2)

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_provider_failure_does_not_publish_partial_manifest(self, planner, images):
        planner.side_effect = self._plan
        images.side_effect = RuntimeError("provider unavailable")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            original = {"version": 1, "size": [640, 360], "layers": []}
            path.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                generate_environment_props(path, "A workshop.", provider="openai")
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), original)

    def test_rejects_empty_context(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360], "layers": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                generate_environment_props(path, "")

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_requires_story_named_props_to_be_generated(self, planner, images):
        planner.return_value = {"props": [{
            "name": "Wooden table", "category": "furniture",
            "description": "A sturdy table.", "x": 0.5, "y": 0.7,
            "width": 0.2, "depth": 1.0,
        }], "blueprints": []}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            original = {"version": 1, "size": [640, 360], "layers": []}
            path.write_text(json.dumps(original), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "required story props"):
                generate_environment_props(path, "A workshop.", required_props=["Iron sword"])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), original)
            images.assert_not_called()

    @patch("rig2d.environment_props.generate_image")
    @patch("rig2d.environment_props.generate_json")
    def test_requires_story_requested_visual_states(self, planner, images):
        planner.return_value = {"props": [{
            "name": "Wooden door", "category": "architecture",
            "description": "A wooden door.", "x": 0.5, "y": 0.7,
            "width": 0.2, "depth": 1.0, "interaction": "open_close",
        }], "blueprints": []}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            path.write_text(json.dumps({"version": 1, "size": [640, 360], "layers": []}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "required visual states"):
                generate_environment_props(
                    path, "A room with a door.", required_props=["Wooden door"],
                    required_states={"Wooden door": ["open", "closed"]},
                )
            images.assert_not_called()


if __name__ == "__main__":
    unittest.main()
