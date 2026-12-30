import json
import tempfile
import unittest
from pathlib import Path
from rig2d.addons import AddonManager, AddonError
from rig2d.addon_discovery import discover, install


class Tests(unittest.TestCase):
    def test_discover_install_activate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "example"
            folder.mkdir()
            (folder / "addon.json").write_text(json.dumps({"id":"example", "version":"1"}))
            (folder / "plugin.py").write_text("class Plugin:\n    def start(self, context): pass\n    def stop(self): pass\ndef create_addon(): return Plugin()\n")
            manager = AddonManager()
            self.assertEqual(install(manager, root), ("example",))
            manager.enable("example")
            self.assertEqual(manager.status()["example"][0], "active")
            manager.disable("example")

    def test_reject_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "example"
            folder.mkdir()
            (root / "outside.py").write_text("")
            (folder / "addon.json").write_text(json.dumps({"id":"example", "version":"1", "entry":"../outside.py"}))
            with self.assertRaises(AddonError):
                discover(root)

    def test_reject_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("a", "b"):
                folder = root / name
                folder.mkdir()
                (folder / "plugin.py").write_text("")
                (folder / "addon.json").write_text(json.dumps({"id":"same", "version":"1"}))
            with self.assertRaises(AddonError):
                discover(root)


if __name__ == "__main__":
    unittest.main()
