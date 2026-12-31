import tempfile
import unittest
from pathlib import Path

from rig2d.character_identity import create_identity_lock, resolve_character_identity


class CharacterIdentityTests(unittest.TestCase):
    def test_locked_visual_package_and_voice_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "ari"
            package.mkdir()
            asset = package / "character.json"
            asset.write_text('{"name":"Ari"}', encoding="utf-8")
            (package / "textures").mkdir()
            (package / "textures" / "head.png").write_bytes(b"stable-image")
            lock = create_identity_lock("Ari", "ari/character.json", root,
                                        provider="openai", voice_id="alloy")
            resolved = resolve_character_identity("Ari", lock, root)
            self.assertEqual(resolved["visual_fingerprint"], lock["visual_fingerprint"])
            self.assertEqual(resolved["voice"]["voice_id"], "alloy")

    def test_visual_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "ari"
            package.mkdir()
            asset = package / "character.json"
            asset.write_text('{"name":"Ari"}', encoding="utf-8")
            lock = create_identity_lock("Ari", "ari/character.json", root)
            asset.write_text('{"name":"Different Ari"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "visual identity changed"):
                resolve_character_identity("Ari", lock, root)

    def test_voice_requires_fixed_provider_and_voice_id(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "ari"
            package.mkdir()
            (package / "character.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "both provider and voice_id"):
                resolve_character_identity("Ari", {
                    "asset": "ari/character.json",
                    "voice": {"provider": "openai"}
                }, root)

    def test_legacy_roster_path_remains_supported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "ari"
            package.mkdir()
            (package / "character.json").write_text("{}", encoding="utf-8")
            result = resolve_character_identity("Ari", "ari/character.json", root)
            self.assertEqual(len(result["visual_fingerprint"]), 64)


if __name__ == "__main__":
    unittest.main()
