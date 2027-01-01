import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from PIL import Image, ImageDraw

from rig2d.ai_text import AIProviderError
from rig2d.asset_pipeline import generate_asset, inspect_png


class AIAssetPipelineTests(unittest.TestCase):
    def _write_png(self, prompt, output, **kwargs):
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        transparent = kwargs.get("transparent_background", False)
        image = Image.new("RGBA", (128, 128), (0, 0, 0, 0) if transparent else (30, 40, 50, 255))
        ImageDraw.Draw(image).rectangle((24, 24, 104, 104), fill=(200, 80, 40, 255))
        image.save(path, format="PNG")
        return path

    def test_validates_visible_transparent_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "layer.png"
            self._write_png("part", path, transparent_background=True)
            report = inspect_png(path, transparent=True, expected_size=(128, 128))
            self.assertEqual(report["width"], 128)
            self.assertEqual(report["alpha_min"], 0)
            self.assertEqual(report["alpha_max"], 255)
            self.assertGreater(report["bytes"], 0)

    def test_rejects_fully_transparent_and_wrong_size_images(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.png"
            Image.new("RGBA", (128, 128), (0, 0, 0, 0)).save(path)
            with self.assertRaisesRegex(ValueError, "no visible pixels"):
                inspect_png(path, transparent=True)
            self._write_png("visible", path)
            with self.assertRaisesRegex(ValueError, "expected"):
                inspect_png(path, expected_size=(256, 256))

    def test_resume_requires_matching_prompt_provider_and_valid_png(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "background.png"
            generate = Mock(side_effect=self._write_png)
            first = generate_asset("forest at dawn", path, "gemini", generate,
                                   resume=True, retry_delay=0)
            second = generate_asset("forest at dawn", path, "gemini", generate,
                                    resume=True, retry_delay=0)
            third = generate_asset("forest at night", path, "gemini", generate,
                                   resume=True, retry_delay=0)
            self.assertFalse(first["cached"])
            self.assertTrue(second["cached"])
            self.assertFalse(third["cached"])
            self.assertEqual(generate.call_count, 2)
            metadata = json.loads(Path(str(path) + ".asset.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["provider"], "gemini")
            self.assertEqual(metadata["prompt_sha256"], hashlib.sha256(b"forest at night").hexdigest())

    def test_retries_provider_failures_and_promotes_only_valid_output(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hero.png"
            calls = {"count": 0}

            def flaky(prompt, output, **kwargs):
                calls["count"] += 1
                if calls["count"] == 1:
                    raise AIProviderError("temporary provider failure")
                return self._write_png(prompt, output, **kwargs)

            result = generate_asset("hero character", path, "openai", flaky,
                                    attempts=3, retry_delay=0)
            self.assertEqual(result["attempts"], 2)
            self.assertTrue(path.is_file())
            self.assertEqual(list(Path(folder).glob("*.tmp.png")), [])

    def test_repeated_invalid_provider_output_fails_without_promoting_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.png"

            def invalid(prompt, output, **kwargs):
                Image.new("RGBA", (128, 128), (0, 0, 0, 0)).save(output)

            with self.assertRaisesRegex(AIProviderError, "after 2 attempts"):
                generate_asset("transparent empty", path, "gemini", invalid,
                               attempts=2, retry_delay=0)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
