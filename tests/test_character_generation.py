import json
import tempfile
import unittest
from pathlib import Path

from rig2d.character_generation import (
    CharacterBrief, OPTIONAL_LAYERS, FACE_VARIANT_LAYERS, REQUIRED_LANDMARKS, REQUIRED_LAYERS, VIEWS,
    build_character_prompt, build_generation_request, validate_generation_manifest,
    build_rig_reference_prompt, rig_reference_schema, build_visual_style_reference,
    write_generation_request,
)


class CharacterGenerationTests(unittest.TestCase):
    def setUp(self):
        self.brief = CharacterBrief(
            name="Nour",
            description="A young desert cartographer with a crescent-shaped birthmark.",
            palette=("indigo", "sand", "copper"),
            distinguishing_features=("crescent birthmark below the left eye", "short curly hair"),
        )

    def test_request_locks_identity_and_requests_views_layers_and_joints(self):
        request = build_generation_request(self.brief, "nour_main")
        self.assertEqual(request["identity_lock"]["name"], "Nour")
        self.assertEqual(request["required_views"], list(VIEWS))
        self.assertEqual(request["required_layers"], list(REQUIRED_LAYERS))
        self.assertEqual(request["optional_layers"], list(OPTIONAL_LAYERS))
        self.assertEqual(request["face_variant_layers"], list(FACE_VARIANT_LAYERS))
        self.assertIn("eyes_happy", request["deliverables"]["face_variant_layers"])
        self.assertEqual(request["required_landmarks"], list(REQUIRED_LANDMARKS))
        self.assertIn("same exact character", request["prompt"])
        self.assertEqual(request["canvas"]["color"], "RGBA")
        self.assertEqual(request["rig_schema"]["bone_hierarchy"]["left_lower_arm"], "left_upper_arm")
        self.assertEqual(request["rig_schema"]["layer_bindings"]["forearm_left"], "left_lower_arm")

    def test_prompt_requests_face_overlays_and_joint_pivots(self):
        prompt = build_character_prompt(self.brief)
        self.assertIn("flattened model sheet is reference material", prompt)
        self.assertIn("hidden overlap", prompt)
        self.assertIn("machine-readable", prompt)
        self.assertIn("shoulder_left", prompt)
        self.assertIn("hair_front", prompt)
        self.assertIn("eyes_happy", prompt)
        self.assertIn("left_upper_arm", prompt)
        self.assertIn("forearm_left -> left_lower_arm", prompt)
        self.assertIn("Preserve the reference character's own design language", prompt)
        self.assertIn("Do not convert it into a stickman", prompt)
        self.assertIn("expressive sharp white eye shapes", build_visual_style_reference())

    def test_rejects_unsafe_character_id(self):
        with self.assertRaises(ValueError):
            build_generation_request(self.brief, "../nour")

    def test_manifest_validation_accepts_complete_relative_files(self):
        files = {f"view:{view}": f"references/{view}.png" for view in VIEWS}
        files.update({f"layer:{part}": f"layers/{part}.png" for part in REQUIRED_LAYERS})
        manifest = {
            "schema_version": 1, "character_id": "nour_main",
            "identity_lock": {"name": "Nour", "description": "Cartographer"},
            "files": files,
        }
        self.assertEqual(validate_generation_manifest(manifest), [])

    def test_manifest_validation_rejects_missing_and_traversal_paths(self):
        manifest = {
            "schema_version": 1, "character_id": "nour_main",
            "identity_lock": {"name": "Nour", "description": "Cartographer"},
            "files": {"view:front": "../outside.png"},
        }
        errors = validate_generation_manifest(manifest)
        self.assertTrue(any("unsafe relative path" in error for error in errors))
        self.assertTrue(any("missing file entry" in error for error in errors))

    def test_manifest_validation_accepts_safe_optional_layers(self):
        files = {f"view:{view}": f"references/{view}.png" for view in VIEWS}
        files.update({f"layer:{part}": f"layers/{part}.png" for part in REQUIRED_LAYERS})
        files["layer:eyes"] = "layers/eyes.png"
        manifest = {"schema_version": 1, "character_id": "nour_main",
                    "identity_lock": {"name": "Nour", "description": "Cartographer"},
                    "files": files}
        self.assertEqual(validate_generation_manifest(manifest), [])

    def test_write_request_creates_json_and_prompt(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_generation_request(self.brief, "nour_main", directory)
            self.assertTrue(path.is_file())
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["character_id"], "nour_main")
            self.assertTrue((Path(directory) / "generation_prompt.txt").is_file())
            self.assertTrue((Path(directory) / "rig_reference_prompt.txt").is_file())
            self.assertTrue((Path(directory) / "rig_schema.json").is_file())
            self.assertTrue((Path(directory) / "visual_style_reference.txt").is_file())


if __name__ == "__main__":
    unittest.main()
