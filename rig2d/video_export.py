"""Streaming MP4 export from UnifiedSceneSession; no frame accumulation."""
import shutil
import subprocess
import tempfile
from pathlib import Path
from math import isfinite
from .audio_engine_bridge import mux_audio_track

def iter_scene_frames(session,duration,fps,camera_at,viewport,plan_at=None,quality=4,safe=True,background=(0,0,0,0)):
    if not isfinite(duration) or duration<=0 or type(fps)!=int or not 1<=fps<=120:
        raise ValueError("invalid export timing")
    if len(viewport)!=2 or any(type(v)!=int or v<=0 for v in viewport):
        raise ValueError("invalid viewport")
    count=int(duration*fps)
    if count<1: raise ValueError("duration must produce at least one frame")
    session.reset()
    for i in range(count):
        t=i/fps
        camera=camera_at(t)
        plan=plan_at(t) if plan_at else None
        frame=session.frame(t,camera,viewport,plan,quality,safe,background)
        yield frame.convert("RGB")

def export_session_mp4(session,output,duration,fps,camera_at,viewport,plan_at=None,dialogue=(),music=None,quality=4,safe=True,effects=(),music_volume=.16,duck_music=True):
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("FFmpeg is required on PATH")
    w,h=viewport
    if w%2 or h%2: raise ValueError("H.264 output requires even viewport dimensions")
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    if not isfinite(duration) or duration<=0 or type(fps)!=int or not 1<=fps<=120: raise ValueError("invalid export timing")
    count=int(duration*fps)
    if count<1: raise ValueError("duration must produce at least one frame")
    with tempfile.TemporaryDirectory() as d:
        silent=Path(d)/"silent.mp4"
        # Prioritize visual fidelity over encoding speed at the maximum quality level.
        quality_settings = {
            1: ("veryfast", "22"),
            2: ("medium", "18"),
            3: ("slow", "14"),
            4: ("slow", "12"),
        }
        if type(quality) is not int or quality not in quality_settings:
            raise ValueError("quality must be an integer from 1 to 4")
        preset, crf = quality_settings[quality]
        proc=subprocess.Popen([
            ffmpeg, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
            "-r", str(fps), "-i", "-", "-an",
            "-c:v", "libx264", "-preset", preset, "-crf", crf,
            "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(silent)
        ], stdin=subprocess.PIPE)
        try:
            for frame in iter_scene_frames(session,duration,fps,camera_at,viewport,plan_at,quality,safe):
                proc.stdin.write(frame.tobytes())
            proc.stdin.close()
            if proc.wait()!=0: raise RuntimeError("FFmpeg video encoding failed")
        except BaseException:
            if proc.poll() is None: proc.kill()
            proc.wait()
            raise
        if dialogue or music or effects:
            mux_audio_track(silent,output,duration,dialogue,music,effects,music_volume,duck_music)
        else:
            shutil.copyfile(silent,output)
    return {"path":str(output),"frames":count,"fps":fps,"duration":count/fps,"size":viewport}
