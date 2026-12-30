import unittest
from rig2d.addons import Manifest, AddonError
from rig2d.addon_runtime import Runtime

class ContractTests(unittest.TestCase):
    def test_missing_declared_service_rolls_back(self):
        runtime=Runtime()
        class Incomplete:
            def start(self,context): pass
            def stop(self): pass
        runtime.register(Manifest("incomplete","1",provides=("test.missing",)),Incomplete)
        with self.assertRaises(AddonError): runtime.enable("incomplete")
        self.assertEqual(runtime.registry.snapshot(),())
        self.assertEqual(runtime.entries["incomplete"].state,"failed")

    def test_cleanup_error_does_not_leak_services(self):
        runtime=Runtime()
        class Broken:
            def start(self,context):
                context.services["publish"]("test.value",lambda:1)
                raise ValueError("original")
            def stop(self): raise RuntimeError("cleanup")
        runtime.register(Manifest("broken","1",provides=("test.value",)),Broken)
        with self.assertRaises(AddonError) as caught: runtime.enable("broken")
        self.assertIsInstance(caught.exception.__cause__,ValueError)
        self.assertEqual(runtime.registry.snapshot(),())

    def test_repeated_enable_is_idempotent(self):
        runtime=Runtime()
        class Provider:
            def start(self,context): context.services["publish"]("test.value",lambda:2)
            def stop(self): pass
        runtime.register(Manifest("provider","1",provides=("test.value",)),Provider)
        runtime.enable("provider");runtime.enable("provider")
        self.assertEqual(runtime.registry.call("test.value"),2)
        runtime.disable("provider")
        self.assertEqual(runtime.registry.snapshot(),())

if __name__=="__main__": unittest.main()
