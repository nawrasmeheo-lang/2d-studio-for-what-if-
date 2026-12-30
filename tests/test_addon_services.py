import unittest
from rig2d.addons import AddonError
from rig2d.addon_services import ServiceRegistry

class ServiceTests(unittest.TestCase):
    def test_publish_call(self):
        registry = ServiceRegistry()
        registry.publish("mesh", "deform", 1, lambda x: x * 2)
        self.assertEqual(registry.call("deform", 4), 8)

    def test_version_selection(self):
        registry = ServiceRegistry()
        registry.publish("mesh", "deform", 1, lambda: 1)
        registry.publish("mesh", "deform", 2, lambda: 2)
        self.assertEqual(registry.call("deform", version=2), 2)

    def test_ambiguity(self):
        registry = ServiceRegistry()
        for name in ("a", "b"):
            registry.publish(name, "render", 1, lambda: None)
        with self.assertRaises(AddonError):
            registry.resolve("render")

    def test_revoke(self):
        registry = ServiceRegistry()
        registry.publish("a", "render", 1, lambda: None)
        self.assertEqual(registry.revoke("a"), 1)
        self.assertEqual(registry.snapshot(), ())
        with self.assertRaises(AddonError):
            registry.resolve("render")

    def test_duplicate(self):
        registry = ServiceRegistry()
        registry.publish("a", "render", 1, lambda: None)
        with self.assertRaises(AddonError):
            registry.publish("a", "render", 1, lambda: None)

if __name__ == "__main__":
    unittest.main()
