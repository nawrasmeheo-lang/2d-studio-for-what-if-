import json
import tempfile
import unittest
from pathlib import Path

from rig2d.construction import (
    Blueprint, BlueprintPart, Inventory, apply_blueprint_to_environment,
    blueprint_from_dict,
)


class BlueprintApplicationTests(unittest.TestCase):
    def test_materializes_blueprint_parts_and_persists_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            env_path = root / "environment.json"
            env_path.write_text(json.dumps({
                "version": 1, "size": [640, 360],
                "layers": [{"asset": "background.png", "depth": 1}],
                "props": [{
                    "id": "wall-panel", "name": "Wall panel", "category": "architecture",
                    "asset": "props/wall.png", "position": [20, 20], "size": [64, 64],
                    "depth": 1, "interaction": "buildable",
                }],
            }), encoding="utf-8")
            inventory_path = root / "inventory.json"
            inventory_path.write_text(json.dumps({"items": {"wood": 3}}), encoding="utf-8")
            blueprint = Blueprint("cabin", "Cabin", 16, (
                BlueprintPart("north-wall", "wall-panel", (33, 65), (64, 64), 1,
                              materials={"wood": 3}),
            ))
            result = apply_blueprint_to_environment(env_path, blueprint, inventory_path)
            environment = json.loads(env_path.read_text(encoding="utf-8"))
            inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
            built = environment["props"][-1]
            self.assertEqual(built["id"], "cabin-north-wall")
            self.assertEqual(built["position"], [32.0, 64.0])
            self.assertEqual(built["size"], [64.0, 64.0])
            self.assertEqual(inventory["items"], {})
            self.assertTrue(result["complete"])

    def test_insufficient_inventory_does_not_change_environment_or_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            env_path = root / "environment.json"
            original = {"version": 1, "size": [640, 360], "layers": [],
                        "props": [{"id": "wall", "name": "Wall", "category": "architecture",
                                   "asset": "wall.png", "position": [10, 10], "size": [32, 32]}]}
            env_path.write_text(json.dumps(original), encoding="utf-8")
            inventory_path = root / "inventory.json"
            inventory_path.write_text(json.dumps({"items": {"wood": 1}}), encoding="utf-8")
            blueprint = Blueprint("cabin", "Cabin", 16, (
                BlueprintPart("wall", "wall", (0, 0), (32, 32), 1, materials={"wood": 4}),
            ))
            with self.assertRaisesRegex(ValueError, "insufficient materials"):
                apply_blueprint_to_environment(env_path, blueprint, inventory_path)
            self.assertEqual(json.loads(env_path.read_text(encoding="utf-8")), original)
            self.assertEqual(json.loads(inventory_path.read_text(encoding="utf-8")), {"items": {"wood": 1}})

    def test_blueprint_from_json_data_validates_dependencies(self):
        blueprint = blueprint_from_dict({
            "id": "house", "name": "House", "grid_size": 16,
            "parts": [{"id": "base", "prop_id": "foundation", "position": [0, 0],
                       "size": [64, 16], "depth": 0, "requires": [], "materials": {"stone": 2}}],
        })
        self.assertEqual(blueprint.parts[0].prop_id, "foundation")


if __name__ == "__main__":
    unittest.main()
