import unittest
from character_face import face, apply_face
from rig2d.viseme_alignment import align_text_to_visemes, text_to_visemes

class LipSyncPerformanceTests(unittest.TestCase):
    def test_arabic_diacritics_add_vowel_visemes(self):
        self.assertEqual(text_to_visemes("بَتُبِ"), ["B","AH","T","UW","B","IH"])
    def test_fast_consonants_receive_shorter_time_than_vowels(self):
        cues=align_text_to_visemes("ba",0.0,1.0)
        self.assertLess(cues[0]["end"]-cues[0]["start"],cues[1]["end"]-cues[1]["start"])
    def test_viseme_transition_is_smoothed(self):
        cues=[{"start":0.0,"end":0.12,"shape":"AA"},{"start":0.12,"end":0.30,"shape":"P"}]
        before=face(.119,phonemes=cues)
        boundary=face(.12,phonemes=cues)
        after=face(.145,phonemes=cues)
        self.assertEqual(boundary["mouth_shape"],"P")
        self.assertGreater(boundary["mouth"],0.0)
        self.assertLess(after["mouth"],before["mouth"])
    def test_apply_face_exposes_interpolated_render_channels(self):
        frame=apply_face({},.13,phonemes=[
            {"start":0.0,"end":0.12,"shape":"AA"},{"start":0.12,"end":.3,"shape":"P"}])
        self.assertIn("mouth_width",frame)
        self.assertIn("mouth_roundness",frame)
        self.assertEqual(frame["mouth_shape"],"P")

if __name__=="__main__": unittest.main()
