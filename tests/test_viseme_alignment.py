import unittest

from rig2d.viseme_alignment import (
    VISEME_SHAPES, align_audio_to_visemes, align_text_to_visemes, text_to_visemes,
)


class VisemeAlignmentTests(unittest.TestCase):
    def test_more_than_thirty_distinct_mouth_shapes_exist(self):
        self.assertGreaterEqual(len(VISEME_SHAPES), 40)
        self.assertEqual(len(set(VISEME_SHAPES.values())), len(VISEME_SHAPES))

    def test_english_digraphs_map_as_single_phonetic_units(self):
        self.assertEqual(text_to_visemes("sh"), ["SH"])
        self.assertEqual(text_to_visemes("th"), ["TH"])
        self.assertEqual(text_to_visemes("phone"), ["F", "AO", "N", "EH"])

    def test_arabic_letters_map_without_manual_annotations(self):
        result = text_to_visemes("مرحبا")
        self.assertEqual(result, ["M", "R", "HH", "B", "AA"])

    def test_arabic_tashkeel_adds_vowels_and_shadda_lengthens_consonants(self):
        self.assertEqual(
            text_to_visemes("مُدَرِّس"),
            ["M", "UW", "D", "AH", "R", "IH", "R", "S"],
        )

    def test_alignment_is_monotonic_and_covers_audio_duration(self):
        events = align_text_to_visemes("Hello world", 2.0, 1.5)
        self.assertGreater(len(events), 3)
        self.assertEqual(events[0]["start"], 2.0)
        self.assertEqual(events[-1]["end"], 3.5)
        self.assertTrue(all(e["end"] > e["start"] for e in events))
        self.assertTrue(all(a["start"] <= b["start"] for a, b in zip(events, events[1:])))


    def test_audio_aware_alignment_preserves_real_silence_gaps(self):
        import tempfile
        import wave
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "speech.wav"
            samples = [0] * 200 + [6000] * 200 + [0] * 200 + [6000] * 200 + [0] * 200
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(1000)
                wav.writeframes(b"".join(int(v).to_bytes(2, "little", signed=True) for v in samples))
            events = align_audio_to_visemes("aa", 3.0, 1.0, path)
            self.assertEqual(events[0]["start"], 3.2)
            self.assertAlmostEqual(events[-1]["end"], 3.8, places=2)
            self.assertTrue(all(e["end"] <= 3.4 or e["start"] >= 3.6 for e in events))

    def test_audio_alignment_ignores_steady_noise_and_clips_to_duration(self):
        import tempfile
        import wave
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "noisy.wav"
            samples = [300] * 200 + [6000] * 200 + [300] * 200
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(1000)
                wav.writeframes(b"".join(
                    int(v).to_bytes(2, "little", signed=True) for v in samples
                ))
            events = align_audio_to_visemes("aa", 2.0, 0.5, path)
            self.assertEqual(events[0]["start"], 2.2)
            self.assertAlmostEqual(events[-1]["end"], 2.4, places=2)
            self.assertTrue(all(event["end"] <= 2.4 for event in events))

    def test_audio_aware_alignment_falls_back_for_silence(self):
        import tempfile
        import wave
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "silence.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(1000)
                wav.writeframes(b"\x00\x00" * 1000)
            self.assertEqual(align_audio_to_visemes("hello", 1.0, 1.0, path),
                             align_text_to_visemes("hello", 1.0, 1.0))

    def test_rejects_invalid_timing(self):
        with self.assertRaises(ValueError):
            align_text_to_visemes("hello", -1, 1)
        with self.assertRaises(ValueError):
            align_text_to_visemes("hello", 0, 0)


if __name__ == "__main__":
    unittest.main()
