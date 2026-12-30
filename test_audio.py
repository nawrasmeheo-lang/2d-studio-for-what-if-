import array
import math
import tempfile
import unittest
import wave
from pathlib import Path
from audio_engine import wav_envelope, speech_cues, mix_audio

class AudioTests(unittest.TestCase):
    def test_silence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"silent.wav"
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
                w.writeframes(bytes(48000))
            self.assertEqual(wav_envelope(p),[0.0]*24)
            self.assertEqual(speech_cues(p),[])
    def test_voice_envelope(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"voice.wav"
            samples=array.array("h",[int(10000*math.sin(i*2*math.pi*440/24000)) for i in range(24000)])
            with wave.open(str(p),"wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
                w.writeframes(samples.tobytes())
            levels=wav_envelope(p)
            self.assertEqual(len(levels),24)
            self.assertTrue(all(0<v<=1 for v in levels))
            self.assertEqual(len(speech_cues(p)),24)

if __name__=="__main__": unittest.main()
