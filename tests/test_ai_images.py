import os
import tempfile
import unittest
from unittest.mock import patch
from rig2d.ai_images import generate_image
from rig2d.ai_text import AIProviderError


class AIImageTests(unittest.TestCase):
    def test_missing_openai_key(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(AIProviderError, "OPENAI_API_KEY"):
            generate_image("A background", "out.png", provider="openai")

    def test_missing_gemini_key(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(AIProviderError, "GEMINI_API_KEY"):
            generate_image("A background", "out.png", provider="gemini")

    def test_gemini_transparency_instruction_uses_a_real_newline(self):
        import base64
        import json

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                png = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode("ascii")
                return json.dumps({"candidates": [{"content": {"parts": [
                    {"inlineData": {"data": png}}
                ]}}]}).encode("utf-8")

        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
                with patch("rig2d.ai_images.urlopen", return_value=Response()) as request:
                    generate_image(
                        "A transparent icon",
                        os.path.join(folder, "icon.png"),
                        provider="gemini",
                        transparent_background=True,
                    )
            payload = json.loads(request.call_args.args[0].data.decode("utf-8"))
            prompt = payload["contents"][0]["parts"][0]["text"]
            self.assertIn("icon\nThe output", prompt)
            self.assertNotIn("icon\\nThe output", prompt)


if __name__ == "__main__":
    unittest.main()
