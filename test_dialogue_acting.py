import unittest
from dialogue_acting import speech_envelope,dialogue_frame
class DialogueTest(unittest.TestCase):
    def test_smooth_edges(self):
        c=[(1,2,.8)]; self.assertEqual(speech_envelope(1,c),0); self.assertAlmostEqual(speech_envelope(1.12,c),.8); self.assertEqual(speech_envelope(2,c),0)
    def test_no_mutation(self):
        f={'mouth':0,'expression':'angry'}; out=dialogue_frame(f,1.5,[(1,2,1)]); self.assertNotIn('gesture',f); self.assertEqual(out['gesture'],'fist'); self.assertGreater(out['mouth'],0)
    def test_overlap(self): self.assertAlmostEqual(speech_envelope(1.5,[(1,2,.3),(1,2,.8)]),.8)
if __name__=='__main__': unittest.main()
