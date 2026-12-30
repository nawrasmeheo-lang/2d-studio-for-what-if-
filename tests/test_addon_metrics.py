import unittest
from rig2d.addon_metrics import Metrics
from rig2d.addon_services import ServiceRegistry

class MetricsTests(unittest.TestCase):
    def test_success_and_failure(self):
        registry=ServiceRegistry()
        registry.publish("test","test.value",1,lambda x:1/x)
        ticks=iter([0.,.01,.02,.05,.06,.10])
        metrics=Metrics(capacity=2,clock=lambda:next(ticks))
        self.assertEqual(metrics.call(registry,"test.value",2),.5)
        with self.assertRaises(ZeroDivisionError):
            metrics.call(registry,"test.value",0)
        metrics.call(registry,"test.value",1)
        report=metrics.report()["test.value"]
        self.assertEqual(report["calls"],2)
        self.assertEqual(report["failures"],1)
        self.assertAlmostEqual(report["mean_ms"],35)
        self.assertAlmostEqual(report["max_ms"],40)

if __name__=="__main__":
    unittest.main()
