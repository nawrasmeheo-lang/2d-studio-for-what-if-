import unittest
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from unittest.mock import patch
from audio_engine import mix_audio

class AudioMixTests(unittest.TestCase):
    def test_effects_are_delayed_and_music_is_ducked_under_dialogue(self):
        with patch("audio_engine.executable", return_value="ffmpeg"), patch("audio_engine.run") as run:
            mix_audio("out.wav", 12, [("voice.wav", 2.5)], "music.wav",
                      [("door.wav", 4.0, .7)], music_volume=.2)
        args=run.call_args.args[0]
        graph=args[args.index("-filter_complex")+1]
        self.assertIn("adelay=2500:all=1", graph)
        self.assertIn("adelay=4000:all=1", graph)
        self.assertIn("sidechaincompress", graph)
        self.assertIn("asplit=2", graph)
        self.assertIn("volume=0.2", graph)
    def test_effects_can_mix_without_dialogue(self):
        with patch("audio_engine.executable", return_value="ffmpeg"), patch("audio_engine.run") as run:
            mix_audio("out.wav", 5, effects=[("impact.wav", 1.0)])
        graph=run.call_args.args[0][run.call_args.args[0].index("-filter_complex")+1]
        self.assertIn("adelay=1000:all=1", graph)
        self.assertNotIn("sidechaincompress", graph)
    def test_invalid_effect_volume_is_rejected(self):
        with self.assertRaises(ValueError): mix_audio("out.wav", 5, effects=[("impact.wav", 1, 5)])
    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg is required for mixer integration")
    def test_ffmpeg_renders_dialogue_effects_and_ducked_music(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name,duration,freq in (("voice.wav",1,440),("music.wav",3,110),("impact.wav",.25,880)):
                subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",
                                f"sine=frequency={freq}:duration={duration}","-ar","44100",
                                "-ac","2",str(root/name)],check=True)
            output=root/"mix.wav"
            mix_audio(output,2.5,[(root/"voice.wav",.4)],root/"music.wav",
                      [(root/"impact.wav",1.2,.5)])
            with wave.open(str(output),"rb") as result:
                self.assertAlmostEqual(result.getnframes()/result.getframerate(),2.5,delta=.03)
                self.assertEqual(result.getnchannels(),2)

if __name__=="__main__": unittest.main()
