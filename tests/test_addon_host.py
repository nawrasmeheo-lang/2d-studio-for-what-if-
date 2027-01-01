import unittest

from rig2d.addon_contributions import Contribution, ContributionRegistry
from rig2d.addon_host import create_engine, invoke_action
from rig2d.addons import AddonError


class FakeEngine:
    def report(self):
        return {"backend": {"hardware_available": False}}
    def render_primitives(self, viewport, commands):
        return (viewport, commands)


class AddonHostTests(unittest.TestCase):
    def setUp(self):
        self.registry = ContributionRegistry()

    def test_engine_provider_is_created_by_id(self):
        self.registry.register("demo", Contribution(
            "render.engine", "demo.renderer", "Demo renderer", FakeEngine
        ))
        engine = create_engine(self.registry, "demo.renderer", lambda: None)
        self.assertIsInstance(engine, FakeEngine)

    def test_missing_engine_uses_builtin_fallback(self):
        fallback = FakeEngine()
        self.assertIs(create_engine(self.registry, "missing", lambda: fallback), fallback)

    def test_invalid_engine_contract_is_rejected(self):
        self.registry.register("demo", Contribution(
            "render.engine", "demo.bad", "Bad renderer", lambda: object()
        ))
        with self.assertRaises(AddonError):
            create_engine(self.registry, "demo.bad", lambda: FakeEngine())

    def test_actions_call_the_registered_factory(self):
        seen = []
        item = self.registry.register("demo", Contribution(
            "tool", "demo.tool", "Demo tool", lambda host: seen.append(host)
        ))
        host = object()
        invoke_action(item, host)
        self.assertEqual(seen, [host])

    def test_panel_cannot_be_invoked_as_action(self):
        item = self.registry.register("demo", Contribution(
            "ui.panel", "demo.panel", "Demo panel", lambda parent: parent
        ))
        with self.assertRaises(AddonError):
            invoke_action(item, object())


if __name__ == "__main__":
    unittest.main()
