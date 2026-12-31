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


if __name__ == "__main__":
    unittest.main()
