import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.cinematic_orchestrator import inspect_shot, require_approved_shots


class CinematicShotReviewTests(unittest.TestCase):
    def test_missing_video_is_failed_and_blocks_episode(self):
        with tempfile.TemporaryDirectory() as folder:
            report = inspect_shot(Path(folder) / "missing.mp4", 4.0, (1280, 720), folder)
            self.assertEqual(report["status"], "fail")
            with self.assertRaisesRegex(RuntimeError, "shot review"):
                require_approved_shots([report])

    def test_valid_probe_creates_review_report_and_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            shot = Path(folder) / "shot.mp4"
            shot.write_bytes(b"mock video")
            probe = {"format": {"duration": "4.0"}, "streams": [
                {"codec_type": "video", "width": 1280, "height": 720}
            ]}
            with patch("rig2d.cinematic_orchestrator._probe", return_value=probe), \
                 patch("rig2d.cinematic_orchestrator._preview", return_value=True):
                report = inspect_shot(shot, 4.0, (1280, 720), folder)
            self.assertEqual(report["status"], "pass")
            self.assertTrue(Path(report["report"]).is_file())
            saved = json.loads(Path(report["report"]).read_text(encoding="utf-8"))
            self.assertEqual(saved["status"], "pass")

    def test_wrong_dimensions_require_review_and_block_auto_assembly(self):
        with tempfile.TemporaryDirectory() as folder:
            shot = Path(folder) / "shot.mp4"
            shot.write_bytes(b"mock video")
            probe = {"format": {"duration": "4.0"}, "streams": [
                {"codec_type": "video", "width": 640, "height": 360}
            ]}
            with patch("rig2d.cinematic_orchestrator._probe", return_value=probe), \
                 patch("rig2d.cinematic_orchestrator._preview", return_value=True):
                report = inspect_shot(shot, 4.0, (1280, 720), folder)
            self.assertEqual(report["status"], "review")
            with self.assertRaisesRegex(RuntimeError, "shot review"):
                require_approved_shots([report])


if __name__ == "__main__":
    unittest.main()
