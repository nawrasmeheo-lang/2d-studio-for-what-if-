"""Offline end-to-end test for story manifest -> rendered episode MP4.

This exercises the real scene renderer, shot review, episode assembly, procedural
music mix, and final FFprobe validation without external AI credentials.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from produce_story import produce_story


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg and FFprobe are required for offline E2E rendering")
class OfflineStoryEndToEndTests(unittest.TestCase):
    def test_manifest_to_reviewed_episode_mp4(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # Tiny deterministic assets keep this test fast and independent of AI APIs.
            background = Image.new("RGBA", (64, 64), (24, 48, 72, 255))
            background.save(root / "background.png")

            character = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
            draw = ImageDraw.Draw(character)
            draw.ellipse((8, 2, 24, 18), fill=(240, 190, 130, 255))
            draw.rectangle((10, 18, 22, 30), fill=(60, 150, 220, 255))
            character.save(root / "hero.png")

            (root / "hero.json").write_text(json.dumps({
                "version": 1,
                "bones": [{"name": "root", "parent": None,
                           "rest": {"x": 16, "y": 16}}],
                "parts": [{"name": "body", "texture": "hero.png",
                           "z": 0, "step": 8, "threshold": 0}],
            }), encoding="utf-8")

            (root / "environment.json").write_text(json.dumps({
                "version": 1,
                "size": [64, 64],
                "layers": [{"asset": "background.png"}],
                "anchors": {"center": [32, 32]},
            }), encoding="utf-8")

            manifest = root / "scene-0001.json"
            manifest.write_text(json.dumps({
                "version": 1,
                "environment": "environment.json",
                "duration": 1.0,
                "actors": [{
                    "id": "hero",
                    "asset": "hero.json",
                    "anchor": "center",
                    "scale": 1.0,
                    "z": 1,
                    "motion": [],
                    "face_events": [],
                    "phonemes": [],
                }],
                "camera": [{"time": 0, "center": [32, 32], "zoom": 1.0}],
                "metadata": {"mood": "calm", "dialogue": []},
                "prop_events": [],
            }), encoding="utf-8")

            story = root / "story.txt"
            story.write_text("A hero stands beneath a quiet sky.", encoding="utf-8")
            output = root / "episode.mp4"

            result = produce_story(
                story, root / "environment.json", root / "hero.json", output,
                fps=8, viewport=(64, 64), quality=1, seconds_per_scene=1.0,
                tts_provider="openai", planned_manifests=[manifest],
            )

            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertEqual(result["shots"], 1)
            self.assertAlmostEqual(result["duration_seconds"], 1.0, delta=0.3)
            self.assertTrue(Path(result["subtitles"]).is_file())
            self.assertEqual(len(result["shot_reviews"]), 1)
            self.assertEqual(result["shot_reviews"][0]["status"], "pass")
            self.assertTrue(Path(result["music"]).is_file())

            probe = subprocess.run([
                shutil.which("ffprobe"), "-v", "error",
                "-show_entries", "stream=codec_type,codec_name,width,height",
                "-show_entries", "format=duration",
                "-of", "json", str(output),
            ], check=True, capture_output=True, text=True)
            metadata = json.loads(probe.stdout)
            video = next(stream for stream in metadata["streams"]
                         if stream["codec_type"] == "video")
            self.assertEqual((video["width"], video["height"]), (64, 64))
            self.assertEqual(video["codec_name"], "h264")
            self.assertTrue(any(stream["codec_type"] == "audio"
                                for stream in metadata["streams"]))
            self.assertAlmostEqual(float(metadata["format"]["duration"]),
                                   1.0, delta=0.35)


if __name__ == "__main__":
    unittest.main()
