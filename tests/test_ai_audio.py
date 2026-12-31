import os
import tempfile
import unittest
from unittest.mock import patch
from rig2d.ai_audio import generate_speech
from rig2d.ai_text import AIProviderError


class AISpeechTests(unittest.TestCase):
    def test_missing_openai_key(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(AIProviderError, "OPENAI_API_KEY"):
            generate_speech("Hello", "voice.mp3", provider="openai")

    def test_missing_gemini_key(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(AIProviderError, "GEMINI_API_KEY"):
            generate_speech("Hello", "voice.wav", provider="gemini")

    def test_rejects_empty_text(self):
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            generate_speech("  ", "voice.mp3", provider="openai")


if __name__ == "__main__":
    unittest.main()
