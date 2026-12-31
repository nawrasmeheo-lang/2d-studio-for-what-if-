import unittest

from rig2d.viseme_alignment import (
    VISEME_SHAPES, align_text_to_visemes, text_to_visemes,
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

    def test_alignment_is_monotonic_and_covers_audio_duration(self):
        events = align_text_to_visemes("Hello world", 2.0, 1.5)
        self.assertGreater(len(events), 3)
        self.assertEqual(events[0]["start"], 2.0)
        self.assertEqual(events[-1]["end"], 3.5)
        self.assertTrue(all(e["end"] > e["start"] for e in events))
        self.assertTrue(all(a["start"] <= b["start"] for a, b in zip(events, events[1:])))

    def test_rejects_invalid_timing(self):
        with self.assertRaises(ValueError):
            align_text_to_visemes("hello", -1, 1)
        with self.assertRaises(ValueError):
            align_text_to_visemes("hello", 0, 0)


if __name__ == "__main__":
    unittest.main()
