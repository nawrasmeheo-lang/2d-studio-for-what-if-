"""Sequential deterministic performance playback with explicit secondary state."""
from dataclasses import dataclass
from math import isfinite
from .motion_controller import MotionController
from .secondary import Spring,lock_foot,FootLock
from .render_cache import RenderCache

@dataclass
class PlaybackState:
    time:float=0.
    angular:dict=None
    feet:dict=None
    def __post_init__(self):
        if self.angular is None:self.angular={}
        if self.feet is None:self.feet={}

class PerformancePlayer:
    def __init__(self,character,events=(),cues=(),poses=None,secondary_bones=("torso","head")):
        self.character=character
        self.events=tuple(events);self.cues=tuple(cues)
        self.controller=MotionController(character.rig,poses)
        self.secondary_bones=tuple(secondary_bones)
        self.state=PlaybackState()
        self.cache=RenderCache()
    def reset(self):self.state=PlaybackState()
    def seek(self,t,fps=60):
        if not isfinite(t) or t<0 or not 1<=fps<=240:raise ValueError("invalid seek")
        self.reset()
        # Fixed simulation ticks make random access reproducible and frame-rate independent.
        tick=1/fps
        while self.state.time+tick<t-1e-10:self.advance(self.state.time+tick)
        return self.advance(t)
    def advance(self,t):
        if not isfinite(t) or t<self.state.time:raise ValueError("time must be monotonic")
        tick=1/60
        while self.state.time+tick<t-1e-10:
            self._step(self.state.time+tick)
        return self._step(t)
    def _step(self,t):
        pose=self.controller.sample(t,self.events,self.cues)
        dt=t-self.state.time
        if not self.state.angular:
            self.state.angular={n:Spring((pose[n].rotation,0.)) for n in self.secondary_bones if n in pose}
        pose,angular=self.controller.secondary_pose(pose,self.state.angular,dt,self.secondary_bones)
        self.state.angular=angular;self.state.time=t
        return pose
    def frame(self,t,size,quality=2,safe=True):
        return self.cache.scene(self.character.parts,self.advance(t),size,quality,safe)
    def frames(self,duration,fps,size,quality=2,safe=True):
        if not isfinite(duration) or duration<=0 or not 1<=fps<=240:raise ValueError("invalid playback settings")
        self.reset()
        for i in range(int(duration*fps)):
            t=i/fps
            yield self.frame(t,size,quality,safe)
