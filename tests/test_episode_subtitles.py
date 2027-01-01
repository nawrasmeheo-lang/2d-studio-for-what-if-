import json
import tempfile
import unittest
from pathlib import Path

from produce_story import write_episode_subtitles


class EpisodeSubtitleTests(unittest.TestCase):
    def test_srt_offsets_dialogue_across_shots_and_sorts_cues(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first = root / "first.json"
            second = root / "second.json"
            first.write_text(json.dumps({
                "duration": 4,
                "metadata": {"dialogue": [{"character": "Ari", "lines": [
                    {"text": "Hello", "start": 1, "end": 2}
                ]}]}
            }), encoding="utf-8")
            second.write_text(json.dumps({
                "duration": 3,
                "metadata": {"dialogue": [{"character": "Mira", "lines": [
                    {"text": "Welcome!", "start": 0.5, "end": 1.5}
                ]}]}
            }), encoding="utf-8")
            target = write_episode_subtitles([first, second], root / "episode.srt")
            srt = target.read_text(encoding="utf-8")
            self.assertIn("00:00:01,000 --> 00:00:02,000", srt)
            self.assertIn("00:00:04,500 --> 00:00:05,500", srt)
            self.assertIn("Ari: Hello", srt)
            self.assertIn("Mira: Welcome!", srt)
            self.assertEqual(srt.count("-->"), 2)

    def test_edit_plan_offsets_subtitles_by_transition_overlap(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            first = root / "first.json"
            second = root / "second.json"
            first.write_text(json.dumps({
                "duration": 4, "metadata": {"dialogue": []}
            }), encoding="utf-8")
            second.write_text(json.dumps({
                "duration": 3, "metadata": {"dialogue": [{"character": "Mira", "lines": [
                    {"text": "Welcome!", "start": 0.5, "end": 1.5}
                ]}]}
            }), encoding="utf-8")
            edit_plan = {"timeline": [
                {"shot": "first.json", "episode_in": 0.0},
                {"shot": "second.json", "episode_in": 3.84},
            ]}
            target = write_episode_subtitles(
                [first, second], root / "episode.srt", edit_plan=edit_plan
            )
            self.assertIn("00:00:04,340 --> 00:00:05,340", target.read_text(encoding="utf-8"))

    def test_embeds_srt_as_selectable_mov_text_track(self):
        import subprocess
        from unittest.mock import patch
        from produce_story import embed_episode_subtitles
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "episode.mp4"
            video.write_bytes(b"video")
            subtitles = root / "episode.srt"
            subtitles.write_text("1\\n00:00:00,000 --> 00:00:01,000\\nAri: Hi\\n", encoding="utf-8")
            def fake_ffmpeg(args, **kwargs):
                Path(args[-1]).write_bytes(b"video with subtitle track")
                return subprocess.CompletedProcess(args, 0)
            with patch("produce_story.shutil.which", return_value="ffmpeg"), patch(
                    "produce_story.subprocess.run", side_effect=fake_ffmpeg) as run:
                self.assertTrue(embed_episode_subtitles(video, subtitles))
                command = run.call_args.args[0]
                self.assertIn("mov_text", command)
                self.assertIn("0:a?", command)
            self.assertEqual(video.read_bytes(), b"video with subtitle track")

    def test_real_ffmpeg_output_contains_selectable_subtitle_stream(self):
        import json
        import shutil
        import subprocess
        from unittest import skipUnless
        from produce_story import embed_episode_subtitles
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.skipTest("FFmpeg and FFprobe are required for subtitle mux integration")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "episode.mp4"
            subtitles = root / "episode.srt"
            subprocess.run([
                shutil.which("ffmpeg"), "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1",
                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", str(video)
            ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            subtitles.write_text(
                "1\n00:00:00,000 --> 00:00:00,900\nAri: Hello\n",
                encoding="utf-8")
            self.assertTrue(embed_episode_subtitles(video, subtitles))
            probe = subprocess.run([
                shutil.which("ffprobe"), "-v", "error", "-show_streams",
                "-of", "json", str(video)
            ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            streams = json.loads(probe.stdout)["streams"]
            self.assertTrue(any(s.get("codec_type") == "subtitle"
                                and s.get("codec_name") == "mov_text" for s in streams))

    def test_empty_srt_does_not_rewrite_video(self):
        from produce_story import embed_episode_subtitles
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "episode.mp4"
            video.write_bytes(b"video")
            subtitles = root / "episode.srt"
            subtitles.write_text("", encoding="utf-8")
            self.assertFalse(embed_episode_subtitles(video, subtitles))
            self.assertEqual(video.read_bytes(), b"video")

    def test_rejects_dialogue_outside_shot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "bad.json"
            manifest.write_text(json.dumps({
                "duration": 2,
                "metadata": {"dialogue": [{"character": "Ari", "lines": [
                    {"text": "Late", "start": 1, "end": 3}
                ]}]}
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside its source shot"):
                write_episode_subtitles([manifest], root / "bad.srt")


if __name__ == "__main__":
    unittest.main()
