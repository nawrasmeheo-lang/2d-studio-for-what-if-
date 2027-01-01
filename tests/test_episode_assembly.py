import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from produce_story import assemble_episode_video


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "FFmpeg and FFprobe are required for transition assembly")
class EpisodeAssemblyTests(unittest.TestCase):
    def _clip(self, path, color):
        subprocess.run([
            shutil.which("ffmpeg"), "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c={color}:s=64x64:r=10:d=1",
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path),
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def _duration(self, path):
        result = subprocess.run([
            shutil.which("ffprobe"), "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return float(result.stdout.strip())

    def test_crossfade_reduces_duration_and_produces_valid_mp4(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second, output = root / "a.mp4", root / "b.mp4", root / "episode.mp4"
            self._clip(first, "red")
            self._clip(second, "blue")
            plan = {"timeline": [
                {"source_out": 1.0, "transition_in": {"type": "cut", "duration": 0}},
                {"source_out": 1.0, "transition_in": {"type": "crossfade", "duration": .2}},
            ]}
            assemble_episode_video([first, second], plan, output, 10, (64, 64))
            self.assertTrue(output.is_file())
            self.assertAlmostEqual(self._duration(output), 1.8, delta=.12)

    def test_hard_cut_keeps_full_duration(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first, second, output = root / "a.mp4", root / "b.mp4", root / "episode.mp4"
            self._clip(first, "red")
            self._clip(second, "blue")
            plan = {"timeline": [
                {"source_out": 1.0, "transition_in": {"type": "cut", "duration": 0}},
                {"source_out": 1.0, "transition_in": {"type": "cut", "duration": 0}},
            ]}
            assemble_episode_video([first, second], plan, output, 10, (64, 64))
            self.assertAlmostEqual(self._duration(output), 2.0, delta=.12)


if __name__ == "__main__":
    unittest.main()
