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
