"""Resolution-independent 2D camera interpolation and projection."""
from dataclasses import dataclass
from bisect import bisect_right
from math import isfinite
from .scene_schema import CameraKey, point

@dataclass(frozen=True)
class CameraState:
    center: tuple
    zoom: float = 1.0
    def __post_init__(self):
        object.__setattr__(self,"center",point(self.center))
        if not isfinite(self.zoom) or self.zoom<=0: raise ValueError("invalid zoom")
    def project(self, world, viewport):
        x,y=point(world); w,h=point(viewport)
        if w<=0 or h<=0: raise ValueError("invalid viewport")
        return ((x-self.center[0])*self.zoom+w/2,(y-self.center[1])*self.zoom+h/2)
    def unproject(self, screen, viewport):
        x,y=point(screen); w,h=point(viewport)
        return ((x-w/2)/self.zoom+self.center[0],(y-h/2)/self.zoom+self.center[1])

def sample_camera(keys,time,default):
    if not isfinite(time): raise ValueError("invalid time")
    if not keys: return CameraState(point(default))
    if any(not isinstance(k,CameraKey) for k in keys): raise TypeError("invalid camera keys")
    if any(a.time>=b.time for a,b in zip(keys,keys[1:])): raise ValueError("unordered camera keys")
    i=bisect_right([k.time for k in keys],time)
    if i==0: k=keys[0]; return CameraState(k.center,k.zoom)
    if i==len(keys): k=keys[-1]; return CameraState(k.center,k.zoom)
    a,b=keys[i-1],keys[i]
    t=(time-a.time)/(b.time-a.time)
    t=t*t*(3-2*t)
    return CameraState(tuple(x+(y-x)*t for x,y in zip(a.center,b.center)),a.zoom+(b.zoom-a.zoom)*t)
