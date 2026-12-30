"""Stream automatically directed scenes to an MP4 without storing all frames."""
import shutil
import subprocess
import tempfile
from pathlib import Path
from scene_renderer import render_frame, transition
from audio_engine import mix_audio, mux_video

def encode_scenes(scenes,output,fps=24,size=(640,360),transition_seconds=.25,dialogue=(),music=None):
    if not scenes: raise ValueError("No scenes")
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("Install FFmpeg")
    width,height=size
    if width%2 or height%2 or fps<=0: raise ValueError("Use positive FPS and even dimensions")
    counts=[max(1,round(s["duration"]*fps)) for s in scenes]
    overlaps=[min(round(transition_seconds*fps),counts[i]//2,counts[i+1]//2) for i in range(len(counts)-1)]
    total=sum(counts)-sum(overlaps)
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        video=Path(tmp)/"silent.mp4"
        audio=Path(tmp)/"mix.wav"
        proc=subprocess.Popen([ffmpeg,"-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",str(video)],stdin=subprocess.PIPE)
        def frame(i,j):
            return render_frame(scenes[i],j/fps,size)
        try:
            for i,n in enumerate(counts):
                left=overlaps[i-1] if i else 0
                right=overlaps[i] if i<len(overlaps) else 0
                for j in range(left,n-right):
                    proc.stdin.write(frame(i,j).tobytes())
                if right:
                    for k in range(right):
                        a=frame(i,n-right+k)
                        b=frame(i+1,k)
                        proc.stdin.write(transition(a,b,(k+1)/(right+1)).tobytes())
            proc.stdin.close()
            if proc.wait()!=0: raise RuntimeError("FFmpeg video encoding failed")
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        mix_audio(audio,total/fps,dialogue,music)
        mux_video(video,audio,output)
    return {"frames":total,"duration":total/fps,"path":str(output)}
