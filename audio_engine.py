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

def mix_audio(output,duration,dialogue=(),music=None,effects=(),music_volume=.16,duck_music=True):
    """Mix dialogue, timed effects and optional looping music into one PCM WAV.

    The output is bounded to the requested scene duration.

    dialogue items are (WAV path, start seconds). Effects accept
    (path, start) or (path, start, volume). Music is automatically ducked
    under dialogue when duck_music is enabled.
    """
    if not math.isfinite(duration) or duration<=0: raise ValueError("duration must be positive")
    if not math.isfinite(music_volume) or not 0<=music_volume<=2: raise ValueError("music_volume must be between 0 and 2")
    dialogue=tuple(dialogue); effects=tuple(effects)
    for item in dialogue:
        if len(item)!=2 or not math.isfinite(float(item[1])) or item[1]<0: raise ValueError("dialogue items must be (path, non-negative start)")
    normal_effects=[]
    for item in effects:
        if len(item) not in (2,3): raise ValueError("effects items must be (path, start[, volume])")
        path,start=item[:2]; volume=float(item[2]) if len(item)==3 else 1.0
        if not math.isfinite(float(start)) or start<0 or not math.isfinite(volume) or not 0<=volume<=4:
            raise ValueError("invalid sound effect timing or volume")
        normal_effects.append((path,float(start),volume))
    args=[executable("ffmpeg"),"-y","-f","lavfi","-i","anullsrc=r=44100:cl=stereo"]
    for path,_ in dialogue: args.extend(["-i",str(path)])
    for path,_,_ in normal_effects: args.extend(["-i",str(path)])
    if music: args.extend(["-stream_loop","-1","-i",str(music)])
    filters=[f"[0:a]atrim=duration={duration}[base]"]
    dialogue_labels=[]
    for i,(_,start) in enumerate(dialogue,1):
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={round(start*1000)}:all=1,atrim=duration={duration}[d{i}]")
        dialogue_labels.append(f"[d{i}]")
    next_input=1+len(dialogue)
    if dialogue_labels:
        filters.append("".join(dialogue_labels)+f"amix=inputs={len(dialogue_labels)}:duration=longest:normalize=0,atrim=duration={duration}[dialogue]")
    effect_labels=[]
    for index,(path,start,volume) in enumerate(normal_effects):
        input_index=next_input+index; label=f"e{index}"
        filters.append(f"[{input_index}:a]aresample=44100,aformat=channel_layouts=stereo,volume={volume},adelay={round(start*1000)}:all=1,atrim=duration={duration}[{label}]")
        effect_labels.append(f"[{label}]")
    if effect_labels:
        filters.append("".join(effect_labels)+f"amix=inputs={len(effect_labels)}:duration=longest:normalize=0,atrim=duration={duration}[effects]")
    labels=["[base]"]
    if dialogue_labels: labels.append("[dialogue]")
    if effect_labels: labels.append("[effects]")
    if music:
        music_index=next_input+len(normal_effects)
        filters.append(f"[{music_index}:a]aresample=44100,aformat=channel_layouts=stereo,volume={music_volume}[music]")
        if dialogue_labels and duck_music:
            filters.append("[dialogue]asplit=2[dialogue_sc][dialogue_mix]")
            filters.append("[music][dialogue_sc]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=350[ducked]")
            labels[labels.index("[dialogue]")]="[dialogue_mix]"
            labels.append("[ducked]")
        else:
            labels.append("[music]")
    filters.append("".join(labels)+f"amix=inputs={len(labels)}:duration=longest:normalize=0,alimiter=limit=0.95,atrim=duration={duration}[out]")
    args.extend(["-filter_complex",";".join(filters),"-map","[out]","-c:a","pcm_s16le",str(output)])
    run(args)

def mux_video(video,audio,output):
    run([executable("ffmpeg"),"-y","-i",str(video),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-shortest",str(output)])
