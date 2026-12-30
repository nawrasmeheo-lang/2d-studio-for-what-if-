"""Automatic story-performance compiler.

Converts explicit actor cues into timed, deterministic performances.
No network, editor or model inference required.
"""
import re
from dataclasses import dataclass
from character_director import Performance

RULES=[
("run",("يركض","ركض","يجري","run","rush")),
("walk",("يمشي","مشى","يتقدم","walk","approach")),
("jump",("يقفز","قفز","jump")),
("attack",("يهاجم","يضرب","هجوم","attack","strike")),
("block",("يدافع","يصد","block","guard")),
("hurt",("يتألم","يتراجع","hurt","recoil")),
("fall",("يسقط","سقط","fall","collapse")),
("crouch",("ينحني","ينخفض","crouch","duck")),
("turn",("يلتفت","يدور","turn")),
("sit",("يجلس","جلس","sit"))]
EMOTIONS={"غاضب":"angry","بغضب":"angry","خائف":"scared","بسعادة":"happy","حزين":"sad","مندهش":"surprised","مصمم":"determined"}
DURATIONS={"idle":1.2,"walk":2.,"run":1.2,"jump":1.,"attack":.9,"block":.8,"hurt":.7,"fall":1.2,"crouch":.7,"turn":.7,"sit":1.}
@dataclass(frozen=True)
class Cue:
    action:str
    duration:float
    expression:str="neutral"
    distance:float=0.

def parse(text):
    cues=[]
    for sentence in re.split(r"[.!?؟؛\n]+",text.lower()):
        if not sentence.strip(): continue
        action=next((a for a,words in RULES if any(w in sentence for w in words)),"idle")
        emotion=next((e for word,e in EMOTIONS.items() if word in sentence),"neutral")
        cues.append(Cue(action,DURATIONS[action],emotion,60. if action=="run" else 35. if action=="walk" else 0.))
    return cues or [Cue("idle",1.2)]

def compile_performance(cues):
    clips=[]; emotions=[]; t=0.; x=0.
    for cue in cues:
        if cue.duration<=0: raise ValueError("Duration must be positive")
        end=t+cue.duration
        clips.append(dict(action=cue.action,start=t,end=end,**{"from":x,"to":x+cue.distance}))
        emotions.append(dict(expression=cue.expression,start=t,end=end))
        x+=cue.distance; t=end
    return Performance(clips,emotions),t

def compile_story(text):
    return compile_performance(parse(text))
