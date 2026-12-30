import unittest
from rig2d.addon_bootstrap import create_runtime
from rig2d.native_backend import python_deform_points

class MeshAddonTests(unittest.TestCase):
    def test_service_matches_reference(self):
        runtime = create_runtime()
        runtime.enable("mesh_acceleration")
        points = [(1,2), (-4,5)]
        matrix = (1,0,0,1,3,4)
        self.assertEqual(runtime.registry.call("mesh.affine", points, matrix),
                         python_deform_points(points, matrix))
        runtime.disable("mesh_acceleration")
        self.assertEqual(runtime.registry.snapshot(), ())

    def test_empty_mesh(self):
        runtime = create_runtime()
        runtime.enable("mesh_acceleration")
        self.assertEqual(runtime.registry.call("mesh.affine", [], (1,0,0,1,0,0)), [])

    def test_invalid_matrix(self):
        runtime = create_runtime()
        runtime.enable("mesh_acceleration")
        with self.assertRaises(ValueError):
            runtime.registry.call("mesh.affine", [(0,0)], (1,2))

    def test_optional_native(self):
        runtime = create_runtime(native_mesh=True)
        runtime.enable("mesh_acceleration")
        result = runtime.registry.call("mesh.affine", [(1,2)], (1,0,0,1,3,4))
        self.assertEqual(result, [(4,6)])

if __name__ == "__main__":
    unittest.main()
