"""Resolution-independent 2D camera interpolation and projection."""
from dataclasses import dataclass
from bisect import bisect_right
from math import isfinite

from .easing import apply_easing
from .scene_schema import CameraKey, point


@dataclass(frozen=True)
class CameraState:
    center: tuple
    zoom: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "center", point(self.center))
        if not isfinite(self.zoom) or self.zoom <= 0:
            raise ValueError("invalid zoom")

    def project(self, world, viewport):
        x, y = point(world)
        w, h = point(viewport)
        if w <= 0 or h <= 0:
            raise ValueError("invalid viewport")
        return ((x - self.center[0]) * self.zoom + w / 2,
                (y - self.center[1]) * self.zoom + h / 2)

    def unproject(self, screen, viewport):
        x, y = point(screen)
        w, h = point(viewport)
        return ((x - w / 2) / self.zoom + self.center[0],
                (y - h / 2) / self.zoom + self.center[1])


def sample_camera(keys, time, default, easing="smoothstep"):
    """Sample camera keys with an explicit, selectable cinematic easing curve."""
    if not isfinite(time):
        raise ValueError("invalid time")
    apply_easing(0.5, easing)
    if not keys:
        return CameraState(point(default))
    if any(not isinstance(key, CameraKey) for key in keys):
        raise TypeError("invalid camera keys")
    if any(a.time >= b.time for a, b in zip(keys, keys[1:])):
        raise ValueError("unordered camera keys")
    index = bisect_right([key.time for key in keys], time)
    if index == 0:
        key = keys[0]
        return CameraState(key.center, key.zoom)
    if index == len(keys):
        key = keys[-1]
        return CameraState(key.center, key.zoom)
    start, end = keys[index - 1], keys[index]
    progress = (time - start.time) / (end.time - start.time)
    progress = apply_easing(progress, easing)
    center = tuple(a + (b - a) * progress
                   for a, b in zip(start.center, end.center))
    return CameraState(center, start.zoom + (end.zoom - start.zoom) * progress)
