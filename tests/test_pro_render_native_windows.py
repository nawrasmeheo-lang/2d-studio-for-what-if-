import unittest

try:
    from _pro_render_native import probe_hardware, render_rgba
except ImportError:
    probe_hardware = None
    render_rgba = None


class NativeDirect2DTests(unittest.TestCase):
    def test_native_renderer_produces_rgba_pixels_when_dx11_is_available(self):
        if probe_hardware is None or render_rgba is None:
            self.skipTest("native extension is not installed")
        available, detail = probe_hardware()
        if not available:
            self.skipTest(detail)
        pixels, backend = render_rgba(
            16,
            12,
            [
                (0, 1.0, 1.0, 7.0, 6.0, 255, 0, 0, 255),
                (1, 9.0, 1.0, 6.0, 6.0, 0, 255, 0, 255),
            ],
        )
        self.assertEqual(len(pixels), 16 * 12 * 4)
        self.assertIn("direct2d-d3d11", backend)
        self.assertEqual(tuple(pixels[(3 * 16 + 3) * 4:(3 * 16 + 3) * 4 + 4]), (255, 0, 0, 255))


if __name__ == "__main__":
    unittest.main()
