"""Automatic layered motion controller; independent of UI and external engines."""
from dataclasses import dataclass
from math import sin,pi,isfinite
from .core import Transform
from .pose_library import combine,breathing

@dataclass(frozen=True)
class MotionEvent:
    start:float
    end:float
    name:str
    strength:float=1.
    def __post_init__(self):
        if not all(isfinite(x) for x in (self.start,self.end,self.strength)) or self.start<0 or self.end<=self.start or not 0<=self.strength<=1:raise ValueError("invalid event")
    def weight(self,t):
        if not self.start<=t<self.end:return 0.
        phase=(t-self.start)/(self.end-self.start)
        return self.strength*sin(pi*phase)**2

class MotionController:
    """Generate walk/run/jump channels and combine authored performance cues."""
    def __init__(self,rig,poses=None):
        self.rig=rig;self.poses=poses or {}
    def sample(self,t,events=(),cues=()):
        if not isfinite(t) or t<0:raise ValueError("invalid time")
        pose={n:b.rest for n,b in self.rig.bones.items()}
        channels={}
        for event in events:
            if event.name not in ("walk","run","jump","idle"):raise ValueError("unknown motion "+event.name)
            channels[event.name]=max(channels.get(event.name,0),event.weight(t))
        walk=channels.get("walk",0);run=channels.get("run",0);jump=channels.get("jump",0)
        speed=walk+2*run;phase=2*pi*t*(1.5+1.2*run)
        def rotate(name,delta):
            if name in pose:
                p=pose[name];pose[name]=Transform(p.x,p.y,p.rotation+delta,p.sx,p.sy)
        for side,sign in (("left",1),("right",-1)):
            swing=sin(phase)*sign*speed
            rotate(side+"_upper_leg",swing*.45)
            rotate(side+"_lower_leg",max(0,-swing)*.7)
            rotate(side+"_upper_arm",-swing*.35)
            rotate(side+"_lower_arm",max(0,swing)*.25)
            rotate(side+"_upper_leg",jump*sign*.35)
            rotate(side+"_lower_leg",jump*.65)
        rotate("torso",run*.12+jump*.08)
        if "root" in pose:
            p=pose["root"];pose["root"]=Transform(p.x,p.y-abs(sin(phase))*speed*2-jump*18,p.rotation,p.sx,p.sy)
        pose=breathing(pose,t,amplitude=.015*(1-max(walk,run,jump)))
        return combine(pose,self.poses,cues,t)
