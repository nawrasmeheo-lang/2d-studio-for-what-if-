import tempfile
import unittest
import wave
from pathlib import Path
from rig2d.procedural_audio import generate_effect, generate_music, scene_effect_tracks

class ProceduralAudioTests(unittest.TestCase):
    def test_music_and_effects_are_real_wav_files(self):
        with tempfile.TemporaryDirectory() as folder:
            music=generate_music(1.5,Path(folder)/"music.wav","tense")
            effect=generate_effect("impact",Path(folder)/"impact.wav")
            for path in (music,effect):
                with wave.open(str(path),"rb") as audio:
                    self.assertEqual(audio.getnchannels(),2)
                    self.assertGreater(audio.getnframes(),0)
    def test_scene_actions_create_timed_effect_tracks(self):
        with tempfile.TemporaryDirectory() as folder:
            tracks=scene_effect_tracks({"actors":[{"motion":[
                {"name":"jump","start":1.2,"end":2.0},
                {"name":"attack","start":2.2,"end":3.0}
            ]}]},folder,shot_offset=4)
            self.assertEqual([round(t,2) for _,t in tracks],[5.2,6.2])
            self.assertTrue(all(path.is_file() for path,_ in tracks))

if __name__=="__main__":
    unittest.main()
