import os
import unittest
from unittest.mock import patch

from rig2d.ai_text import AIProviderError, available_providers, generate_text


class AITextProviderTests(unittest.TestCase):
    def test_available_providers_reports_only_presence(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "GEMINI_API_KEY": "g-secret"}, clear=True):
            self.assertEqual(available_providers(), {"openai": True, "gemini": True})

    def test_missing_openai_key_is_clear_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(AIProviderError, "OPENAI_API_KEY"):
                generate_text("hello", provider="openai")

    def test_missing_gemini_key_is_clear_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(AIProviderError, "GEMINI_API_KEY"):
                generate_text("hello", provider="gemini")

    def test_unknown_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "provider must"):
            generate_text("hello", provider="other")

    def test_empty_prompt_is_rejected(self):
        with self.assertRaises(ValueError):
            generate_text("  ", provider="openai")


if __name__ == "__main__":
    unittest.main()
