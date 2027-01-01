import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from produce_story import _record_cached_shot, _valid_cached_shot


class StoryResumeTests(unittest.TestCase):
    def test_reuses_only_matching_complete_shot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "shot.json"
            manifest.write_text(json.dumps({"duration": 4}), encoding="utf-8")
            shot = root / "shot.mp4"
            shot.write_bytes(b"mock mp4 bytes")
            _record_cached_shot(shot, manifest, 24, (1280, 720), 2)
            completed = type("Probe", (), {"stdout": "4.0", "stderr": ""})()
            with patch("produce_story.shutil.which", return_value="ffprobe"), patch(
                    "produce_story.subprocess.run", return_value=completed) as probe:
                self.assertTrue(_valid_cached_shot(shot, manifest, 24, (1280, 720), 2))
                probe.assert_called_once()
                self.assertFalse(_valid_cached_shot(shot, manifest, 30, (1280, 720), 2))

    def test_rejects_partial_or_wrong_duration_render(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "shot.json"
            manifest.write_text(json.dumps({"duration": 4}), encoding="utf-8")
            shot = root / "shot.mp4"
            shot.write_bytes(b"partial")
            _record_cached_shot(shot, manifest, 24, (1280, 720), 2)
            result = type("Probe", (), {"stdout": "1.2", "stderr": ""})()
            with patch("produce_story.shutil.which", return_value="ffprobe"), patch(
                    "produce_story.subprocess.run", return_value=result):
                self.assertFalse(_valid_cached_shot(shot, manifest, 24, (1280, 720), 2))

    def test_does_not_reuse_without_ffprobe(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "shot.json"
            manifest.write_text(json.dumps({"duration": 2}), encoding="utf-8")
            shot = root / "shot.mp4"
            shot.write_bytes(b"cached")
            _record_cached_shot(shot, manifest, 24, (1280, 720), 2)
            with patch("produce_story.shutil.which", return_value=None):
                self.assertFalse(_valid_cached_shot(shot, manifest, 24, (1280, 720), 2))


if __name__ == "__main__":
    unittest.main()
