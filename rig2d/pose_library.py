"""Layered automatic performance channels. No UI or game engine."""
from dataclasses import dataclass
from math import sin,pi,isfinite
from .core import Transform

@dataclass(frozen=True)
class Cue:
    start:float
    end:float
    channel:str
    amount:float=1.0
    def __post_init__(self):
        if not all(isfinite(x) for x in (self.start,self.end,self.amount)) or self.start<0 or self.end<=self.start or not 0<=self.amount<=1: raise ValueError("invalid cue")
    def weight(self,t,fade=.15):
        if t<self.start or t>=self.end:return 0.
        def ease(x):return x*x*(3-2*x)
        return self.amount*min(ease(min(1,(t-self.start)/fade)),ease(min(1,(self.end-t)/fade))) if fade>0 else self.amount

def combine(base,poses,cues,t):
    """Mix channels in cue order; later overlapping cues take precedence."""
    result=dict(base)
    for cue in cues:
        w=cue.weight(t)
        if not w:continue
        if cue.channel not in poses:raise ValueError("unknown pose: "+cue.channel)
        for name,target in poses[cue.channel].items():
            if name not in result:raise ValueError("unknown bone: "+name)
            result[name]=result[name].blend(target,w)
    return result

def breathing(base,t,bone="torso",amplitude=.025,frequency=.25):
    """Optional subtle torso scale; missing channel is a no-op."""
    if bone not in base:return dict(base)
    out=dict(base);v=base[bone]
    factor=1+amplitude*sin(2*pi*frequency*t)
    out[bone]=Transform(v.x,v.y,v.rotation,v.sx,v.sy*factor)
    return out

def gaze(origin,target,limit=.25):
    """Normalized eye offset toward target, clamped to a unit ellipse."""
    if limit<0:raise ValueError("negative limit")
    x,y=target[0]-origin[0],target[1]-origin[1]
    length=max(1.,(x*x+y*y)**.5)
    return x/length*limit,y/length*limit
