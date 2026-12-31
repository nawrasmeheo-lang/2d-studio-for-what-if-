"""Small stable bridge to the project's existing audio mixer."""
from audio_engine import mix_audio,mux_video
import tempfile
from pathlib import Path

def mux_audio_track(video,output,duration,dialogue=(),music=None):
    with tempfile.TemporaryDirectory() as d:
        audio=Path(d)/"mix.wav"
        mix_audio(audio,duration,dialogue,music)
        mux_video(video,audio,output)
