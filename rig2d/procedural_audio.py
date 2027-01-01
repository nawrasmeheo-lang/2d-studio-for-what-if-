"""Deterministic, offline-generated cinematic music beds and action sound effects."""
from __future__ import annotations
import math
import random
import wave
from pathlib import Path

_RATE = 22050

def _write(path, samples):
    target=Path(path)
    target.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(target),"wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(_RATE)
        frames=bytearray()
        for value in samples:
            value=max(-.98,min(.98,float(value)))
            packed=int(value*32767).to_bytes(2,"little",signed=True)
            frames.extend(packed)
            frames.extend(packed)
            if len(frames)>=65536:
                out.writeframesraw(frames)
                frames.clear()
        if frames:
            out.writeframesraw(frames)
    return target

def generate_music(duration, output, mood="calm"):
    if not math.isfinite(duration) or duration<=0:
        raise ValueError("music duration must be positive")
    minor=mood in {"tense","sad","fearful","dark","impact"}
    scale=(0,3,7,10) if minor else (0,4,7,11)
    root=110.0 if minor else 130.81
    def samples():
        for i in range(int(duration*_RATE)):
            t=i/_RATE
            chord=scale[(int(t/1.5)//4)%len(scale)]
            envelope=min(1.0,t/1.2,max(0.0,(duration-t)/1.8))
            pulse=0.0
            for semitone in (chord,chord+7,chord+12):
                frequency=root*2**(semitone/12)
                pulse+=math.sin(2*math.pi*frequency*t)*.025
                pulse+=math.sin(2*math.pi*frequency*2*t)*.006
            bass=math.sin(2*math.pi*(root/2)*t)*.035
            yield (pulse+bass)*envelope
    return _write(output,samples())

def generate_effect(kind, output, duration=None, seed=7):
    lengths={"footstep":.22,"impact":.48,"jump":.34,"whoosh":.42,"land":.38,"hurt":.36,"door":.7}
    duration=float(duration or lengths.get(kind,.35))
    if not math.isfinite(duration) or duration<=0:
        raise ValueError("effect duration must be positive")
    rng=random.Random(seed)
    base={"footstep":95,"impact":58,"jump":180,"whoosh":320,"land":70,"hurt":130,"door":75}.get(kind,160)
    def samples():
        for i in range(int(duration*_RATE)):
            t=i/_RATE
            p=t/duration
            env=(1-p)**(2.2 if kind in {"impact","land","footstep"} else 1.2)
            noise=(rng.random()*2-1) if kind in {"impact","whoosh","land","door"} else 0
            tone=math.sin(2*math.pi*(base*(1-.72*p))*t)
            yield (tone*.18+noise*(.13 if kind in {"impact","whoosh","land","door"} else 0))*env
    return _write(output,samples())

def scene_effect_tracks(manifest, output_dir, shot_offset=0.0):
    import json
    data=manifest if isinstance(manifest,dict) else json.loads(Path(manifest).read_text(encoding="utf-8"))
    root=Path(output_dir)
    tracks=[]
    root.mkdir(parents=True,exist_ok=True)
    index=len(list(root.glob("effect-*.wav")))
    mapping={"walk":"footstep","run":"footstep","jump":"jump","attack":"whoosh",
             "hurt":"hurt","fall":"land","land":"land","dodge":"whoosh","door":"door"}
    for actor in data.get("actors",[]):
        for event in actor.get("motion",[]):
            kind=mapping.get(event.get("name"))
            if not kind:
                continue
            start=float(event.get("start",0))+float(shot_offset)
            span=max(0.0,float(event.get("end",event.get("start",0)))-float(event.get("start",0)))
            repeats=2 if event.get("name") in {"walk","run"} else 1
            for repeat in range(repeats):
                index+=1
                at=start+(span*.55*repeat if repeats>1 else 0)
                path=root/f"effect-{index:04d}-{kind}.wav"
                generate_effect(kind,path,seed=index)
                tracks.append((path,at))
    return tracks
