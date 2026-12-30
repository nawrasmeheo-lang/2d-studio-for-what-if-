"""Automatic layered motion controller; independent of UI and external engines."""
from dataclasses import dataclass
from math import sin,pi,isfinite
from .core import Transform
from .pose_library import combine,breathing
from .secondary import Spring,spring_step

@dataclass(frozen=True)
class MotionEvent:
    start:float
    end:float
    name:str
    strength:float=1.
    travel:float=0.
    def __post_init__(self):
        if not all(isfinite(x) for x in (self.start,self.end,self.strength,self.travel)) or self.start<0 or self.end<=self.start or not 0<=self.strength<=1:raise ValueError("invalid event")
    def displacement(self,t):
        """Persistent smooth root displacement; travel is signed world distance."""
        u=max(0.,min(1.,(t-self.start)/(self.end-self.start)))
        return self.travel*self.strength*(u-sin(2*pi*u)/(2*pi))
    def weight(self,t):
        if not self.start<=t<self.end:return 0.
        phase=(t-self.start)/(self.end-self.start)
        return self.strength*sin(pi*phase)**2

class MotionController:
    """Generate walk/run/jump channels and combine authored performance cues."""
    def __init__(self,rig,poses=None):
        self.rig=rig;self.poses=poses or {}
    def secondary_pose(self,pose,state,dt,bones=('torso','head'),frequency=12.,damping=.8):
        """Apply explicit-state angular follow-through; caller owns state for replay."""
        out=dict(pose);next_state=dict(state)
        for name in bones:
            if name not in pose:continue
            p=pose[name]
            old=state.get(name,Spring((p.rotation,0.)))
            from math import pi
            target=old.position[0]+(p.rotation-old.position[0]+pi)%(2*pi)-pi
            s=spring_step(old,(target,0.),dt,frequency,damping)
            next_state[name]=s
            out[name]=Transform(p.x,p.y,s.position[0],p.sx,p.sy)
        return out,next_state
    def sample(self,t,events=(),cues=()):
        if not isfinite(t) or t<0:raise ValueError("invalid time")
        pose={n:b.rest for n,b in self.rig.bones.items()}
        channels={};travel=0.
        for event in events:
            if event.name not in ("walk","run","jump","idle"):raise ValueError("unknown motion "+event.name)
            if event.travel and event.name not in ("walk","run"):raise ValueError("travel requires walk or run")
            travel+=event.displacement(t)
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
            p=pose["root"];pose["root"]=Transform(p.x+travel,p.y-abs(sin(phase))*speed*2-jump*18,p.rotation,p.sx,p.sy)
        pose=breathing(pose,t,amplitude=.015*(1-max(walk,run,jump)))
        return combine(pose,self.poses,cues,t)
