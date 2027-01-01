"""Small stable bridge to the project's existing audio mixer."""
from audio_engine import mix_audio,mux_video
import tempfile
from pathlib import Path

def mux_audio_track(video,output,duration,dialogue=(),music=None,effects=(),music_volume=.16,duck_music=True):
    with tempfile.TemporaryDirectory() as d:
        audio=Path(d)/"mix.wav"
        mix_audio(audio,duration,dialogue,music,effects,music_volume,duck_music)
        mux_video(video,audio,output)
