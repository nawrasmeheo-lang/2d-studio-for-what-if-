"""Keyed motion with explicit loop/clamp behavior and shortest-angle interpolation."""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite
from .core import Transform
def smooth(t):return t*t*(3-2*t)
@dataclass
class Clip:
    tracks:dict
    duration:float
    loop:bool=False
    def __post_init__(self):
        if not isfinite(self.duration) or self.duration<=0:raise ValueError("duration must be positive")
        for name,keys in self.tracks.items():
            times=[k[0] for k in keys]
            if not keys or any(not isfinite(t) or t<0 or t>self.duration for t in times) or any(a>=b for a,b in zip(times,times[1:])):raise ValueError("invalid keys: "+name)
    def sample(self,t):
        if not isfinite(t):raise ValueError("invalid time")
        t=t%self.duration if self.loop else max(0,min(t,self.duration))
        out={}
        for n,keys in self.tracks.items():
            i=bisect_right([k[0] for k in keys],t)
            if i==0:out[n]=keys[0][1]
            elif i==len(keys):out[n]=keys[-1][1]
            else:
                a,b=keys[i-1],keys[i]
                out[n]=a[1].blend(b[1],smooth((t-a[0])/(b[0]-a[0])))
        return out
