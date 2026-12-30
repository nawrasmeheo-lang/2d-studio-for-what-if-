import unittest
from unittest.mock import Mock, patch
from rig2d.addons import AddonError
from rig2d.native_backend import NativeBackend, python_deform_points

class BackendTests(unittest.TestCase):
    def test_reference_affine(self):
        self.assertEqual(python_deform_points([(1,2)], (1,0,0,1,3,4)), [(4,6)])

    def test_fake_native_contract(self):
        module = Mock(API_VERSION=1)
        module.deform_points.side_effect = python_deform_points
        with patch("rig2d.native_backend.importlib.import_module", return_value=module):
            backend = NativeBackend().load()
            self.assertEqual(backend.deform_points([(1,2)], (1,0,0,1,3,4)), [(4,6)])

    def test_incompatible_version(self):
        with patch("rig2d.native_backend.importlib.import_module", return_value=Mock(API_VERSION=2)):
            with self.assertRaises(AddonError):
                NativeBackend().load()

    def test_bad_output(self):
        module = Mock(API_VERSION=1)
        module.deform_points.return_value = []
        with patch("rig2d.native_backend.importlib.import_module", return_value=module):
            backend = NativeBackend().load()
            with self.assertRaises(AddonError):
                backend.deform_points([(1,2)], (1,0,0,1,0,0))

    def test_real_native_parity(self):
        try:
            backend = NativeBackend().load()
        except ModuleNotFoundError as exc:
            if exc.name == "ash_native":
                self.skipTest("optional Rust extension not installed")
            raise
        points = [(1.25,-3), (0,0), (8,7)]
        matrix = (0.5,0.2,-0.3,1.1,2,-4)
        expected = python_deform_points(points, matrix)
        for actual, reference in zip(backend.deform_points(points, matrix), expected):
            for a,b in zip(actual, reference):
                self.assertAlmostEqual(a,b)

if __name__ == "__main__":
    unittest.main()
