"""Persistent character playback feeding the unified scene pipeline."""
from dataclasses import dataclass
from math import isfinite
from .actor_surface import ActorPlacement,actor_surface
from .frame_pipeline import FramePipeline,FramePlan

@dataclass(frozen=True)
class ActorTrack:
    player: object
    placement: object
    def __post_init__(self):
        if not callable(getattr(self.player,"frame",None)): raise TypeError("player requires frame()")
        if not callable(self.placement): raise TypeError("placement requires callable(time)")

class UnifiedSceneSession:
    def __init__(self,renderer,environment,actors=()):
        self.pipeline=FramePipeline(renderer,environment)
        self.actors=tuple(actors)
        if not all(isinstance(a,ActorTrack) for a in self.actors): raise TypeError("invalid actor track")
        self.last_time=None
    def reset(self):
        for actor in self.actors:
            reset=getattr(actor.player,"reset",None)
            if callable(reset): reset()
        self.last_time=None
    def frame(self,time,camera,viewport,plan=None,quality=2,safe=True,background=(0,0,0,0)):
        if not isfinite(time) or time<0: raise ValueError("invalid time")
        if self.last_time is not None and time<self.last_time: raise ValueError("reset before seeking")
        surfaces=[]
        try:
            for track in self.actors:
                placement=track.placement(time)
                if not isinstance(placement,ActorPlacement): raise TypeError("invalid placement")
                surfaces.append(actor_surface(track.player,time,camera,viewport,placement,quality,safe))
            frame=self.pipeline.render(camera,viewport,time,surfaces,plan,background)
        except Exception:
            self.reset()
            raise
        self.last_time=time
        return frame
