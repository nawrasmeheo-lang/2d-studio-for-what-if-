import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from rig2d.rig_sheet_import import import_rig_sheet


class RigSheetImportTests(unittest.TestCase):
    def test_analyzes_sheet_and_rebuilds_native_character_package(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "pink_haired_girl.png"
            Image.new("RGB", (640, 960), "white").save(source)
            analysis = {
                "name": "Pink-haired girl",
                "description": "A cheerful chibi girl with bright blue eyes and pink hair.",
                "visual_style": "glossy colorful chibi 2D anime",
                "age_range": "young teen",
                "body_type": "short chibi proportions",
                "costume": "white and blue top, purple skirt, striped socks and blue sneakers",
                "palette": ["pink", "blue", "purple", "white"],
                "distinguishing_features": ["pink bob haircut", "blue polka-dot headband", "large blue eyes"],
                "avoid": ["stickman conversion", "realistic anatomy", "costume changes"],
            }
            with patch("rig2d.rig_sheet_import.analyze_image_json", return_value=analysis) as vision, \\
                 patch("rig2d.rig_sheet_import._generate_character") as generate:
                package = root / "result" / "imported_character"
                package.mkdir(parents=True)
                character = package / "characters" / "pink_haired_girl" / "character.json"
                character.parent.mkdir(parents=True)
                character.write_text("{}", encoding="utf-8")
                generate.return_value = character
                result = import_rig_sheet(source, root / "result", provider="openai")
                vision.assert_called_once()
                self.assertEqual(result["character"], str(character))
                self.assertTrue(Path(result["source_reference"]).is_file())
                self.assertEqual(generate.call_args.args[0]["costume"], analysis["costume"])
                metadata = json.loads((package / "rig_sheet_import.json").read_text())
                self.assertIn("source_rig_sheet.png", metadata["source_image"])

    def test_rejects_unsupported_file_types(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "sheet.txt"
            source.write_text("not an image")
            with self.assertRaisesRegex(ValueError, "PNG, JPEG or WEBP"):
                import_rig_sheet(source, Path(folder) / "out")


if __name__ == "__main__":
    unittest.main()
