"""Audio analysis and montage using standard Python and FFmpeg."""
import array
import math
import os
import shutil
import subprocess
import wave

def executable(name):
    path=shutil.which(name)
    if not path: raise RuntimeError(name+" is required on PATH")
    return path

def run(args):
    return subprocess.run(args,check=True,capture_output=True)

def wav_envelope(path,fps=24):
    """Return normalized RMS mouth-opening levels per video frame."""
    with wave.open(str(path),"rb") as f:
        if f.getsampwidth()!=2: raise ValueError("Use 16-bit PCM WAV")
        rate=f.getframerate(); channels=f.getnchannels()
        samples=array.array("h",f.readframes(f.getnframes()))
    if os.sys.byteorder!="little": samples.byteswap()
    mono=[sum(samples[i:i+channels])/channels for i in range(0,len(samples),channels)]
    levels=[]
    for n in range(math.ceil(len(mono)*fps/rate)):
        chunk=mono[n*rate//fps:(n+1)*rate//fps]
        levels.append(math.sqrt(sum(x*x for x in chunk)/max(1,len(chunk))))
    peak=max(levels,default=0)
    return [min(1,v/(peak*.65)) if peak else 0 for v in levels]

def speech_cues(path,fps=24,threshold=.08):
    levels=wav_envelope(path,fps)
    return [(i/fps,(i+1)/fps,v) for i,v in enumerate(levels) if v>threshold]

def mix_audio(output,duration,dialogue=(),music=None):
    """dialogue is a sequence of (WAV path, start seconds)."""
    if duration<=0: raise ValueError("duration must be positive")
    args=[executable("ffmpeg"),"-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo"]
    for path,start in dialogue:
        if start<0: raise ValueError("Negative start")
        args.extend(["-i",str(path)])
    if music: args.extend(["-stream_loop","-1","-i",str(music)])
    filters=["[0:a]atrim=duration="+str(duration)+"[base]"]
    labels=["[base]"]
    for i,(_,start) in enumerate(dialogue,1):
        delay=round(start*1000)
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={delay}:all=1[d{i}]")
        labels.append(f"[d{i}]")
    if music:
        i=len(dialogue)+1
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.16[m]")
        labels.append("[m]")
    filters.append("".join(labels)+f"amix=inputs={len(labels)}:duration=longest:normalize=0,alimiter=limit=0.95,atrim=duration={duration}[out]")
    args.extend(["-filter_complex",";".join(filters),"-map","[out]","-c:a","pcm_s16le",str(output)])
    run(args)

def mux_video(video,audio,output):
    run([executable("ffmpeg"),"-y","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-shortest",str(output)])
