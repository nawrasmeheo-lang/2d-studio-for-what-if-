import json
import tempfile
import unittest
from pathlib import Path

from rig2d.environment import EnvironmentProp, Layer
from rig2d.environment_manifest import load_environment


class EnvironmentPropModelTests(unittest.TestCase):
    def test_validates_prop_metadata_and_keeps_world_geometry(self):
        prop = EnvironmentProp(
            id="iron_sword", name="Iron sword", category="weapons_tools",
            asset="props/iron_sword.png", position=(240.0, 310.0),
            size=(96.0, 18.0), depth=1.5, interaction="pickup",
            tags=("weapon", "metal"), attachment_points={"right_hand": (0.8, 0.5)},
            states={"default": "props/iron_sword.png", "broken": "props/broken_sword.png"},
        )
        self.assertEqual(prop.position, (240.0, 310.0))
        self.assertEqual(prop.interaction, "pickup")
        self.assertIn("right_hand", prop.attachment_points)

    def test_rejects_invalid_prop_geometry_and_interaction(self):
        base = dict(id="chair", name="Chair", category="furniture",
                    asset="chair.png", position=(10.0, 20.0), size=(40.0, 50.0))
        for override in ({"position": (float("nan"), 0.0)},
                         {"size": (0.0, 2.0)}, {"opacity": 1.5},
                         {"interaction": "teleport"}):
            with self.subTest(override=override):
                with self.assertRaises((ValueError, TypeError)):
                    EnvironmentProp(**(base | override))

    def test_environment_rejects_duplicate_prop_ids(self):
        prop = EnvironmentProp("table", "Table", "furniture", "table.png",
                               (10.0, 20.0), (30.0, 20.0))
        with self.assertRaises(ValueError):
            from rig2d.environment import Environment
            Environment((640, 360), (Layer("bg.png"),), {}, (prop, prop))

    def test_loads_legacy_manifest_without_props(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "bg.png").write_bytes(b"not opened by manifest loader")
            path = root / "environment.json"
            path.write_text(json.dumps({
                "version": 1, "size": [640, 360],
                "layers": [{"asset": "bg.png", "depth": 1.0}],
                "anchors": {"center": [320, 300]},
            }), encoding="utf-8")
            env = load_environment(path)
            self.assertEqual(env.props, ())

    def test_loads_props_and_rejects_asset_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "environment.json"
            path.write_text(json.dumps({
                "version": 1, "size": [640, 360], "layers": [],
                "props": [{
                    "id": "pickaxe", "name": "Pickaxe", "category": "weapons_tools",
                    "asset": "props/pickaxe.png", "position": [200, 250], "size": [80, 20],
                    "depth": 1.2, "interaction": "pickup"
                }]
            }), encoding="utf-8")
            env = load_environment(path)
            self.assertEqual(env.props[0].id, "pickaxe")
            path.write_text(json.dumps({
                "version": 1, "size": [640, 360], "layers": [],
                "props": [{
                    "id": "bad", "name": "Bad", "category": "decoration",
                    "asset": "../escape.png", "position": [0, 0], "size": [10, 10]
                }]
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_environment(path)
    def test_rejects_out_of_bounds_attachment_and_collision(self):
        base = dict(id="door", name="Door", category="architecture",
                    asset="door.png", position=(10, 20), size=(40, 80))
        with self.assertRaises(ValueError):
            EnvironmentProp(**(base | {"attachment_points": {"handle": [1.2, 0.5]}}))
        with self.assertRaises(ValueError):
            EnvironmentProp(**(base | {"collision": [0.8, 0.2, 0.4, 0.5]}))


if __name__ == "__main__":
    unittest.main()
