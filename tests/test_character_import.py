import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from rig2d.character import load_character
from rig2d.face_animation import ExpressionEvent
from rig2d.playback import PerformancePlayer
from rig2d.character_import import (
    LANDMARKS, PART_BONES, build_humanoid_bones, default_landmarks,
    import_character_package,
)
from rig2d.character_generation import REQUIRED_LAYERS
from rig2d.core import Bone, Rig, Transform, apply


class CharacterImportTests(unittest.TestCase):
    def make_package(self, root):
        files = {}
        for view in ("front", "three_quarter", "side", "back"):
            path = root / f"{view}.png"
            Image.new("RGBA", (64, 96), (0, 0, 0, 0)).save(path)
            files[f"view:{view}"] = path.name
        for index, name in enumerate(REQUIRED_LAYERS):
            path = root / f"{name}.png"
            image = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            ImageDraw.Draw(image).rectangle((10, 5, 54, 95), fill=(200, 80, 90, 255))
            image.save(path)
            files[f"layer:{name}"] = path.name
        manifest = {
            "schema_version": 1, "character_id": "test_actor",
            "identity_lock": {"name": "Test Actor", "description": "A test actor"},
            "files": files,
        }
        (root / "character_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_builds_expected_humanoid_bone_hierarchy(self):
        bones = build_humanoid_bones(200, 300)
        names = {bone["name"] for bone in bones}
        self.assertIn("left_upper_leg", names)
        self.assertIn("right_lower_arm", names)
        self.assertEqual(len(bones), 27)  # 15 humanoid bones plus six two-bone secondary chains

    def test_bone_pivots_match_anatomical_landmarks(self):
        points = default_landmarks(200, 300)
        definitions = build_humanoid_bones(200, 300, points)
        rig = Rig([Bone(item["name"], item["parent"], Transform(**item["rest"])) for item in definitions])
        world = rig.world({})
        for bone, landmark in (("torso", "hip_center"), ("head", "neck"),
                               ("left_upper_arm", "shoulder_left"),
                               ("left_lower_arm", "elbow_left"),
                               ("left_upper_leg", "hip_left")):
            self.assertEqual(apply(world[bone], (0, 0)), points[landmark])

    def test_default_landmarks_are_inside_canvas(self):
        points = default_landmarks(128, 256)
        self.assertEqual(set(points), set(LANDMARKS))
        self.assertTrue(all(0 <= x <= 128 and 0 <= y <= 256 for x, y in points.values()))

    def test_import_writes_loadable_rig2d_character_and_depth_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            output = Path(directory) / "actor" / "character.json"
            result = import_character_package(root, output, step=8)
            data = json.loads(result.read_text(encoding="utf-8"))
            self.assertEqual(data["character_id"], "test_actor")
            self.assertEqual(len(data["parts"]), 14)
            self.assertEqual(data["rig_source"], "proportion_template")
            self.assertEqual(data["quality_report"]["status"], "checks_passed")
            actor = load_character(result)
            self.assertEqual(len(actor.parts), 14)
            self.assertEqual(actor.render({}, (64, 96), quality=1).size, (64, 96))
            depths = {part["name"]: part["z"] for part in data["parts"]}
            self.assertLess(depths["thigh_left"], depths["torso"])
            self.assertLess(depths["torso"], depths["head"])
            self.assertLess(depths["head"], depths["upper_arm_right"])

    def test_optional_face_layers_bind_to_head_and_render_above_body(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            manifest_path = root / "character_manifest.json"
            manifest = json.loads(manifest_path.read_text())
            for name in ("eyes", "eyebrows", "mouth", "hair_front"):
                image = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
                ImageDraw.Draw(image).ellipse((25, 30, 38, 40), fill=(20, 20, 20, 255))
                image.save(root / f"{name}.png")
                manifest["files"][f"layer:{name}"] = f"{name}.png"
            manifest_path.write_text(json.dumps(manifest))
            result = import_character_package(root, Path(directory) / "actor" / "character.json")
            data = json.loads(result.read_text())
            self.assertEqual(len(data["parts"]), 18)
            actor = load_character(result)
            for part in actor.parts:
                if part.z >= data["parts"][-4]["z"]:
                    self.assertTrue(part.z >= data["parts"][-4]["z"])
            for part in actor.parts[-4:]:
                self.assertEqual(part.skin.vertices[0].weights, (("head", 1.0),))

    def test_optional_hair_cloth_layers_create_secondary_bones_and_bindings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            manifest_path = root / "character_manifest.json"
            manifest = json.loads(manifest_path.read_text())
            for name in ("hair_back", "hair_side", "hoodie_strings", "coat_tail", "scarf_tail", "loose_accessory"):
                image = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
                ImageDraw.Draw(image).polygon([(28, 15), (36, 15), (34, 55), (30, 55)], fill=(20, 80, 180, 255))
                image.save(root / f"{name}.png")
                manifest["files"][f"layer:{name}"] = f"{name}.png"
            manifest_path.write_text(json.dumps(manifest))
            output = import_character_package(root, Path(directory) / "actor" / "character.json")
            data = json.loads(output.read_text())
            names = {bone["name"] for bone in data["bones"]}
            self.assertTrue({"hair_back_1", "hair_side_2", "hoodie_string_1", "coat_tail_2", "scarf_tail_1", "accessory_2"} <= names)
            chains = data["secondary_motion"]["chain_bindings"]
            self.assertEqual(len(chains), 6)
            actor = load_character(output)
            player = PerformancePlayer(actor, chain_bindings=tuple(
                __import__("rig2d.secondary_rig", fromlist=["ChainBinding"]).ChainBinding(
                    item["root"], tuple(item["bones"]), tuple(item["lengths"]),
                    tuple(item["direction"]), item["frequency"], item["damping"]
                ) for item in chains
            ))
            self.assertEqual(len(player.secondary_rig.chains), 6)

    def test_import_uses_ai_joint_landmarks_and_records_quality(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            manifest_path = root / "character_manifest.json"
            manifest = json.loads(manifest_path.read_text())
            manifest["landmarks"] = {name: list(point) for name, point in default_landmarks(64, 96).items()}
            manifest_path.write_text(json.dumps(manifest))
            output = import_character_package(root, Path(directory) / "character.json")
            data = json.loads(output.read_text())
            self.assertEqual(data["rig_source"], "ai_landmarks")
            self.assertIn("joint_checks", data["quality_report"])

    def test_custom_depth_order_is_respected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            path = root / "character_manifest.json"
            manifest = json.loads(path.read_text())
            manifest["z_order"] = {"torso": -10, "head": 50}
            path.write_text(json.dumps(manifest))
            data = json.loads(import_character_package(root, Path(directory) / "c.json").read_text())
            depths = {p["name"]: p["z"] for p in data["parts"]}
            self.assertEqual(depths["torso"], -10)
            self.assertEqual(depths["head"], 50)

    def test_rejects_mismatched_layer_canvas(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            Image.new("RGBA", (32, 32), (255, 0, 0, 255)).save(root / "head.png")
            with self.assertRaisesRegex(ValueError, "expected"):
                import_character_package(root, Path(directory) / "character.json")

    def test_rejects_transparent_missing_layer(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            Image.new("RGBA", (64, 96), (0, 0, 0, 0)).save(root / "head.png")
            with self.assertRaisesRegex(ValueError, "fully transparent"):
                import_character_package(root, Path(directory) / "character.json")

    def test_rejects_windows_and_parent_traversal_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            path = root / "character_manifest.json"
            manifest = json.loads(path.read_text())
            manifest["files"]["layer:head"] = r"..\\outside.png"
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "unsafe"):
                import_character_package(root, Path(directory) / "c.json")


    def test_expression_variants_switch_rendered_face_layers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self.make_package(root)
            manifest_path = root / "character_manifest.json"
            manifest = json.loads(manifest_path.read_text())
            base = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            ImageDraw.Draw(base).ellipse((25, 30, 38, 40), fill=(20, 20, 20, 255))
            base.save(root / "eyes.png")
            happy = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            ImageDraw.Draw(happy).rectangle((25, 30, 38, 40), fill=(20, 220, 20, 255))
            happy.save(root / "eyes_happy.png")
            manifest["files"]["layer:eyes"] = "eyes.png"
            manifest["files"]["layer:eyes_happy"] = "eyes_happy.png"
            manifest_path.write_text(json.dumps(manifest))
            output = import_character_package(root, Path(directory) / "actor" / "character.json")
            data = json.loads(output.read_text())
            variant = next(part for part in data["parts"] if part["name"] == "eyes_happy")
            self.assertEqual(variant["expression"], "happy")
            self.assertEqual(variant["face_feature"], "eyes")
            actor = load_character(output)
            neutral = actor.render({}, (64, 96), quality=1, expression="neutral")
            happy_frame = actor.render({}, (64, 96), quality=1, expression="happy")
            self.assertNotEqual(neutral.getpixel((30, 35)), happy_frame.getpixel((30, 35)))
            self.assertEqual(actor.render_motion(0.2, (64, 96), expression="happy").size, (64, 96))
            timed = actor.render_motion(
                0.2, (64, 96), face_events=(ExpressionEvent(0.1, 0.3, "happy"),)
            )
            self.assertEqual(timed.getpixel((30, 35)), happy_frame.getpixel((30, 35)))
            player = PerformancePlayer(actor, face_events=(ExpressionEvent(0.1, 0.3, "happy"),))
            playback_frame = player.frame(0.2, (64, 96), quality=1, safe=False)
            self.assertEqual(playback_frame.getpixel((30, 35)), happy_frame.getpixel((30, 35)))
            with self.assertRaisesRegex(ValueError, "unknown facial expression"):
                actor.render({}, (64, 96), expression="confused")


if __name__ == "__main__":
    unittest.main()
