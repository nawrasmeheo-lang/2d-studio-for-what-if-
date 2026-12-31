"""Adapt a character renderer to the unified viewport coordinate system."""
from dataclasses import dataclass
from math import isfinite
from PIL import Image
from .depth_compositor import Surface


@dataclass(frozen=True)
class ActorPlacement:
    position: tuple
    anchor: tuple
    depth: float = 1.
    scale: float = 1.
    opacity: float = 1.

    def __post_init__(self):
        if len(self.position) != 2 or not all(isfinite(x) for x in self.position):
            raise ValueError("invalid position")
        if len(self.anchor) != 2 or not all(isfinite(x) for x in self.anchor):
            raise ValueError("invalid anchor")
        if not isfinite(self.depth):
            raise ValueError("invalid depth")
        if not isfinite(self.scale) or self.scale <= 0:
            raise ValueError("invalid scale")
        if not isfinite(self.opacity) or not 0 <= self.opacity <= 1:
            raise ValueError("invalid opacity")


def actor_source_size(player, viewport):
    """Return the native character canvas size, not the output video size."""
    character = getattr(player, "character", None)
    parts = getattr(character, "parts", ())
    if parts:
        size = getattr(getattr(parts[0], "texture", None), "size", None)
        if size and len(size) == 2 and all(type(v) is int and v > 0 for v in size):
            if any(getattr(part.texture, "size", size) != size for part in parts):
                raise ValueError("character layers must share one source canvas")
            return size
    return tuple(viewport)


def actor_source_anchor(player, viewport):
    """Use the rig root (normally the character's hip/ground pivot) as its anchor."""
    character = getattr(player, "character", None)
    rig = getattr(character, "rig", None)
    bind = getattr(rig, "bind", {})
    if "root" in bind:
        matrix = bind["root"]
        return (matrix[2], matrix[5])
    width, height = actor_source_size(player, viewport)
    return (width / 2, height / 2)


def actor_surface(player, time, camera, viewport, placement, quality=2, safe=True):
    """Anchor is in native character-canvas pixels; position is in world units."""
    if not isinstance(placement, ActorPlacement):
        raise TypeError("invalid placement")
    source_size = actor_source_size(player, viewport)
    source = player.frame(time, source_size, quality=quality, safe=safe).convert("RGBA")
    if source.size != tuple(source_size):
        raise ValueError("unexpected actor frame size")
    x, y = camera.project(placement.position, viewport)
    s = placement.scale * camera.zoom
    if not all(isfinite(v) for v in (x, y, s)) or s <= 0:
        raise ValueError("invalid transform")
    ax, ay = placement.anchor
    matrix = (1 / s, 0, ax - x / s, 0, 1 / s, ay - y / s)
    layer = source.transform(viewport, Image.Transform.AFFINE, matrix,
                             resample=Image.Resampling.BICUBIC)
    return Surface(layer, placement.depth, placement.opacity)
