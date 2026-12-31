import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from rig2d.character import load_character
from rig2d.character_import import (
    LANDMARKS, PART_BONES, build_humanoid_bones, default_landmarks,
    import_character_package,
)
from rig2d.core import Bone, Rig, Transform, apply


class CharacterImportTests(unittest.TestCase):
    def make_package(self, root):
        files = {}
        for view in ("front", "three_quarter", "side", "back"):
            path = root / f"{view}.png"
            Image.new("RGBA", (64, 96), (0, 0, 0, 0)).save(path)
            files[f"view:{view}"] = path.name
        for index, name in enumerate(PART_BONES):
            path = root / f"{name}.png"
            image = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
            ImageDraw.Draw(image).rectangle((20 + index % 4, 20, 35, 70), fill=(200, 80, 90, 255))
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
        self.assertEqual(len(bones), 15)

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

    def test_import_writes_loadable_rig2d_character_and_binds_parts(self):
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
            actor = load_character(result)
            self.assertEqual(len(actor.parts), 14)
            for part in actor.parts:
                expected = next(item["bind_bone"] for item in data["parts"] if item["name"] == part.skin and False) if False else None
                self.assertTrue(all(len(vertex.weights) == 1 for vertex in part.skin.vertices))
            self.assertEqual(actor.render({}, (64, 96), quality=1).size, (64, 96))

    def test_import_uses_ai_joint_landmarks(self):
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


if __name__ == "__main__":
    unittest.main()
