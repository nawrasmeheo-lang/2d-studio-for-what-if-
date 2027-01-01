"""Keyed motion with explicit loop/clamp behavior and shortest-angle interpolation."""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite

from .core import Transform
from .easing import apply_easing


@dataclass
class Clip:
    tracks: dict
    duration: float
    loop: bool = False
    easing: str = "smoothstep"

    def __post_init__(self):
        if not isfinite(self.duration) or self.duration <= 0:
            raise ValueError("duration must be positive")
        # Validate the curve once so sampling cannot fail halfway through a render.
        apply_easing(0.5, self.easing)
        for name, keys in self.tracks.items():
            times = [k[0] for k in keys]
            if (not keys or any(not isfinite(t) or t < 0 or t > self.duration for t in times)
                    or any(a >= b for a, b in zip(times, times[1:]))):
                raise ValueError("invalid keys: " + name)

    def sample(self, t):
        if not isfinite(t):
            raise ValueError("invalid time")
        t = t % self.duration if self.loop else max(0, min(t, self.duration))
        out = {}
        for name, keys in self.tracks.items():
            index = bisect_right([key[0] for key in keys], t)
            if index == 0:
                out[name] = keys[0][1]
            elif index == len(keys):
                out[name] = keys[-1][1]
            else:
                start, end = keys[index - 1], keys[index]
                progress = (t - start[0]) / (end[0] - start[0])
                out[name] = start[1].blend(end[1], apply_easing(progress, self.easing))
        return out
