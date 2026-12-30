import unittest
from rig2d.addons import AddonManager, AddonError, Manifest


class Plugin:
    def __init__(self, name, events, fail=False):
        self.name, self.events, self.fail = name, events, fail
    def start(self, context):
        self.events.append(("start", self.name))
        if self.fail:
            raise RuntimeError("start failure")
    def stop(self):
        self.events.append(("stop", self.name))
    def tick(self):
        if self.fail:
            raise RuntimeError("tick failure")
        return self.name


class Tests(unittest.TestCase):
    def test_dependency_order_and_cascade(self):
        events = []
        m = AddonManager()
        m.register(Manifest("mesh", "1"), lambda: Plugin("mesh", events))
        m.register(Manifest("motion", "1", requires=("mesh",)), lambda: Plugin("motion", events))
        m.enable("motion")
        self.assertEqual(events, [("start", "mesh"), ("start", "motion")])
        with self.assertRaises(AddonError):
            m.disable("mesh")
        m.disable("mesh", cascade=True)
        self.assertEqual(events[-2:], [("stop", "motion"), ("stop", "mesh")])

    def test_cycle_before_start(self):
        m = AddonManager()
        m.register(Manifest("a", "1", requires=("b",)), lambda: None)
        m.register(Manifest("b", "1", requires=("a",)), lambda: None)
        with self.assertRaises(AddonError):
            m.enable("a")
        self.assertEqual(m.status()["a"][0], "registered")

    def test_missing_dependency(self):
        m = AddonManager()
        m.register(Manifest("a", "1", requires=("missing",)), lambda: None)
        with self.assertRaises(AddonError):
            m.enable("a")

    def test_rollback(self):
        events = []
        m = AddonManager()
        m.register(Manifest("a", "1"), lambda: Plugin("a", events))
        m.register(Manifest("b", "1", requires=("a",)), lambda: Plugin("b", events, True))
        with self.assertRaises(AddonError):
            m.enable("b")
        self.assertEqual(events, [("start", "a"), ("start", "b"), ("stop", "b"), ("stop", "a")])
        self.assertEqual(m.status()["a"][0], "registered")
        self.assertEqual(m.status()["b"][0], "failed")

    def test_hook_isolation(self):
        events = []
        m = AddonManager()
        m.register(Manifest("a", "1"), lambda: Plugin("a", events, True))
        m.register(Manifest("b", "1"), lambda: Plugin("b", events))
        # Fail only after activation.
        m.entries["a"].factory = lambda: Plugin("a", events)
        m.enable("a")
        m.enable("b")
        m.entries["a"].instance.fail = True
        self.assertEqual(m.dispatch("tick"), {"b": "b"})
        self.assertIsNotNone(m.status()["a"][1])


if __name__ == "__main__":
    unittest.main()
