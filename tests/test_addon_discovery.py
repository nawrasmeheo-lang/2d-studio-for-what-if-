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

    def test_builtin_addons_register_ui_and_render_engine_contributions(self):
        from rig2d.addon_runtime import Runtime
        from rig2d.addon_host import create_engine
        from rig2d.specialized_renderer import SpecializedRenderEngine
        root = Path(__file__).resolve().parents[1] / "addons"
        runtime = Runtime()
        install(runtime, root)
        for addon_id in runtime.order():
            runtime.enable(addon_id)
        self.assertEqual(
            {item.id for item in runtime.contributions.snapshot("ui.panel")},
            {"example.about", "environment-props.library"},
        )
        self.assertEqual(
            {item.id for item in runtime.contributions.snapshot("ui.command")},
            {"example.hello"},
        )
        self.assertEqual(
            {item.id for item in runtime.contributions.snapshot("tool")},
            {"example.inspect", "environment-props.generate", "environment-props.construct"},
        )
        engine = create_engine(runtime.contributions, "pro-render.engine", SpecializedRenderEngine)
        self.assertIsInstance(engine, SpecializedRenderEngine)
        self.assertTrue(callable(runtime.registry.resolve("render.engine.create").handler))

    def test_discovery_does_not_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "example"
            folder.mkdir()
            marker = root / "executed"
            (folder / "addon.json").write_text(json.dumps({"id":"example", "version":"1"}))
            (folder / "plugin.py").write_text(
                "from pathlib import Path\nPath(" + repr(str(marker)) + ").touch()\n"
                "def create_addon(): return object()\n")
            manager = AddonManager()
            install(manager, root)
            self.assertFalse(marker.exists())
            with self.assertRaises(AddonError):
                manager.enable("example")
            self.assertTrue(marker.exists())

    def test_reject_symlink_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "real"
            target.mkdir()
            link = root / "link"
            try:
                link.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(AddonError):
                discover(root)

    def test_reject_non_object_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "example"
            folder.mkdir()
            (folder / "addon.json").write_text("[]")
            with self.assertRaises(AddonError):
                discover(root)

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
