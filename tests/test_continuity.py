import json
import tempfile
import unittest
from pathlib import Path

from rig2d.continuity import validate_story_continuity


class ContinuityTests(unittest.TestCase):
    def _shot(self, root, name, asset, position):
        env = root / (name + "_env.json")
        env.write_text(json.dumps({"version": 1, "size": [100, 100],
                                   "layers": [{"asset": "bg.png"}]}))
        (root / "bg.png").write_bytes(b"x")
        (root / asset).write_bytes(b"x")
        path = root / (name + ".scene.json")
        path.write_text(json.dumps({
            "version": 1, "environment": env.name, "duration": 2,
            "actors": [{"id": "ari", "character_name": "Ari",
                        "asset": asset, "position": position}],
        }))
        return path

    def test_preserves_identity_and_reports_large_staging_jump(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a = self._shot(root, "one", "ari.png", [10, 10])
            b = self._shot(root, "two", "ari.png", [90, 90])
            report = validate_story_continuity([a, b])
            self.assertTrue(report["valid"])
            self.assertEqual(report["character_count"], 1)
            self.assertEqual(len(report["position_jumps"]), 1)

    def test_rejects_identity_asset_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a = self._shot(root, "one", "ari.png", [10, 10])
            b = self._shot(root, "two", "ari_alt.png", [12, 10])
            with self.assertRaisesRegex(ValueError, "identity asset changed"):
                validate_story_continuity([a, b])


if __name__ == "__main__":
    unittest.main()
