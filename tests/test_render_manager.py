import unittest

from rig2d.addon_contributions import Contribution, ContributionRegistry
from rig2d.render_manager import RenderEngineManager
from rig2d.addons import AddonError


class Engine:
    def __init__(self, name="builtin", fail=False):
        self.name = name
        self.fail = fail

    def render_primitives(self, viewport, commands):
        if self.fail:
            raise RuntimeError("renderer crashed")
        return self.name, viewport, commands

    def report(self):
        return {"engine": self.name}


class RenderEngineManagerTests(unittest.TestCase):
    def setUp(self):
        self.registry = ContributionRegistry()
        self.registry.register("pro-render", Contribution(
            "render.engine", "pro-render.engine", "Pro Render",
            lambda: Engine("pro"),
        ))
        self.manager = RenderEngineManager(self.registry, lambda: Engine())

    def test_lists_and_selects_pro_renderer(self):
        self.assertEqual(self.manager.available(), (
            ("pro-render.engine", "Pro Render", "pro-render"),
        ))
        self.manager.select("pro-render.engine")
        self.assertEqual(self.manager.active_id, "pro-render.engine")
        self.assertEqual(self.manager.render_primitives("view", ["shape"]),
                         ("pro", "view", ["shape"]))

    def test_builtin_is_default(self):
        self.assertEqual(self.manager.render_primitives("view", []),
                         ("builtin", "view", []))
        self.assertIsNone(self.manager.active_id)

    def test_missing_selected_engine_uses_builtin(self):
        manager = RenderEngineManager(self.registry, lambda: Engine(), "missing.engine")
        self.assertEqual(manager.current().name, "builtin")
        self.assertIsNone(manager.active_id)
        self.assertTrue(manager.last_error)

    def test_failed_addon_renderer_falls_back(self):
        self.registry.register("broken-addon", Contribution(
            "render.engine", "broken.engine", "Broken",
            lambda: Engine("broken", fail=True),
        ))
        self.manager.select("broken.engine")
        self.assertEqual(self.manager.render_primitives("view", ["shape"]),
                         ("builtin", "view", ["shape"]))
        self.assertIsNone(self.manager.active_id)
        self.assertIn("renderer crashed", self.manager.last_error)


    def test_scene_export_uses_selected_addon_exporter(self):
        class ExportEngine(Engine):
            def export_mp4(self, *args):
                return {"engine": self.name, "args": args}

        self.registry.register("export-addon", Contribution(
            "render.engine", "export.engine", "Export Engine",
            lambda: ExportEngine("addon"),
        ))
        self.manager.select("export.engine")
        result = self.manager.export_scene(
            "session", "out.mp4", 2.0, 24, lambda t: None, (640, 360)
        )
        self.assertEqual(result["engine"], "addon")
        self.assertEqual(result["args"][:5],
                         ("session", "out.mp4", 2.0, 24, result["args"][4]))
        self.assertEqual(self.manager.active_id, "export.engine")

    def test_scene_export_falls_back_when_addon_export_fails(self):
        class ExportEngine(Engine):
            def export_mp4(self, *args):
                raise RuntimeError("export crashed")

        class BuiltinExportEngine(Engine):
            def export_mp4(self, *args):
                return {"engine": "builtin", "output": args[1]}

        self.registry.register("broken-export", Contribution(
            "render.engine", "broken-export.engine", "Broken Export",
            lambda: ExportEngine("broken"),
        ))
        self.manager = RenderEngineManager(
            self.registry, lambda: BuiltinExportEngine("builtin")
        )
        self.manager.select("broken-export.engine")
        result = self.manager.export_scene(
            "session", "out.mp4", 2.0, 24, lambda t: None, (640, 360)
        )
        self.assertEqual(result, {"engine": "builtin", "output": "out.mp4"})
        self.assertIsNone(self.manager.active_id)
        self.assertIn("export crashed", self.manager.last_error)

    def test_unknown_selection_is_rejected(self):
        with self.assertRaises(AddonError):
            self.manager.select("not-installed")


if __name__ == "__main__":
    unittest.main()
