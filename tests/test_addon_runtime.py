import unittest
from rig2d.addons import Manifest, AddonError
from rig2d.addon_runtime import Runtime

class Plugin:
    def __init__(self, capability=None, fail=False):
        self.capability, self.fail = capability, fail
    def start(self, context):
        if self.capability:
            context.services["publish"](self.capability, lambda x: x + 1)
        if self.fail:
            raise ValueError("startup failure")
    def stop(self):
        pass

class RuntimeTests(unittest.TestCase):
    def test_dependency_service_and_cascade(self):
        rt = Runtime()
        rt.register(Manifest("base", "1", provides=("render",)), lambda: Plugin("render"))
        rt.register(Manifest("consumer", "1", requires=("base",)), Plugin)
        rt.enable("consumer")
        self.assertEqual(rt.registry.call("render", 2), 3)
        with self.assertRaises(AddonError):
            rt.disable("base")
        rt.disable("base", cascade=True)
        self.assertEqual(rt.registry.snapshot(), ())
        self.assertEqual(rt.status()["consumer"][0], "registered")

    def test_failed_start_revokes_services(self):
        rt = Runtime()
        rt.register(Manifest("bad", "1", provides=("render",)), lambda: Plugin("render", True))
        with self.assertRaises(AddonError):
            rt.enable("bad")
        self.assertEqual(rt.registry.snapshot(), ())
        self.assertEqual(rt.status()["bad"][0], "failed")

    def test_undeclared_service_rejected(self):
        rt = Runtime()
        rt.register(Manifest("bad", "1"), lambda: Plugin("render"))
        with self.assertRaises(AddonError):
            rt.enable("bad")
        self.assertEqual(rt.registry.snapshot(), ())

if __name__ == "__main__":
    unittest.main()
