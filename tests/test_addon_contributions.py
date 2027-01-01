import unittest

from rig2d.addon_contributions import Contribution, ContributionRegistry
from rig2d.addons import AddonError, Manifest
from rig2d.addon_runtime import Runtime


class ContributionRegistryTests(unittest.TestCase):
    def test_register_snapshot_and_owner_revoke(self):
        registry = ContributionRegistry()
        panel = Contribution("ui.panel", "sample.settings", "Settings", lambda parent: parent)
        registry.register("sample", panel)
        self.assertEqual(registry.snapshot()[0].id, "sample.settings")
        self.assertEqual(registry.revoke_owner("sample"), 1)
        self.assertEqual(registry.snapshot(), ())

    def test_reject_duplicate_ids_across_owners(self):
        registry = ContributionRegistry()
        first = Contribution("tool", "sample.paint", "Paint", lambda: None)
        second = Contribution("tool", "sample.paint", "Other paint", lambda: None)
        registry.register("one", first)
        with self.assertRaises(AddonError):
            registry.register("two", second)

    def test_reject_invalid_kind_or_factory(self):
        registry = ContributionRegistry()
        with self.assertRaises(AddonError):
            registry.register("sample", Contribution("unknown", "sample.x", "X", lambda: None))
        with self.assertRaises(AddonError):
            registry.register("sample", Contribution("tool", "sample.bad", "Bad", None))

    def test_runtime_enforces_declared_capability_and_revokes(self):
        runtime = Runtime()

        class Plugin:
            def start(self, context):
                context.services["contribute"](
                    Contribution("ui.panel", "sample.panel", "Sample", lambda parent: parent)
                )
            def stop(self):
                pass

        runtime.register(Manifest("sample", "1", provides=("ui.panel",)), Plugin)
        runtime.enable("sample")
        self.assertEqual([item.id for item in runtime.contributions.snapshot()], ["sample.panel"])
        runtime.disable("sample")
        self.assertEqual(runtime.contributions.snapshot(), ())

    def test_runtime_revokes_contributions_when_start_fails_after_registering(self):
        runtime = Runtime()

        class Plugin:
            def start(self, context):
                context.services["contribute"](
                    Contribution("ui.panel", "sample.panel", "Sample", lambda parent: parent)
                )
                raise RuntimeError("failed after registration")
            def stop(self):
                pass

        runtime.register(Manifest("sample", "1", provides=("ui.panel",)), Plugin)
        with self.assertRaises(AddonError):
            runtime.enable("sample")
        self.assertEqual(runtime.contributions.snapshot(), ())

    def test_runtime_rejects_undeclared_contribution_and_rolls_back(self):
        runtime = Runtime()

        class Plugin:
            def start(self, context):
                context.services["contribute"](
                    Contribution("tool", "sample.tool", "Tool", lambda: None)
                )
            def stop(self):
                pass

        runtime.register(Manifest("sample", "1"), Plugin)
        with self.assertRaises(AddonError):
            runtime.enable("sample")
        self.assertEqual(runtime.contributions.snapshot(), ())
        self.assertEqual(runtime.status()["sample"][0], "failed")


if __name__ == "__main__":
    unittest.main()
