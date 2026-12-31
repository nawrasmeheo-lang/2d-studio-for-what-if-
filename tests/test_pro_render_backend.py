import unittest

from rig2d.pro_render_backend import backend_status


class ProRenderBackendStatusTests(unittest.TestCase):
    def test_backend_status_is_explicit_about_active_render_path(self):
        status = backend_status()
        self.assertIn(status["backend"], {"cpu-fallback", "windows-d2d-d3d11"})
        self.assertIn(status["render_path"], {"python-cpu"})
        self.assertIsInstance(status["hardware_available"], bool)
        self.assertIsInstance(status["native_module_loaded"], bool)
        self.assertTrue(status["detail"])


if __name__ == "__main__":
    unittest.main()
