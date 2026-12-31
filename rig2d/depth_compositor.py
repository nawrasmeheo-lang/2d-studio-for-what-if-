"""Depth-ordered RGBA scene compositor."""
from dataclasses import dataclass
from math import isfinite
from PIL import Image

@dataclass(frozen=True)
class Surface:
    image: Image.Image
    depth: float
    opacity: float = 1.
    def __post_init__(self):
        if not isinstance(self.image,Image.Image): raise TypeError("expected image")
        if not isfinite(self.depth): raise ValueError("invalid depth")
        if not isfinite(self.opacity) or not 0<=self.opacity<=1: raise ValueError("invalid opacity")

def composite_depth(size,surfaces,background=(0,0,0,0)):
    """Higher depth is nearer; equal depth retains submission order."""
    out=Image.new("RGBA",size,background)
    for surface in sorted(surfaces,key=lambda x:x.depth):
        if surface.image.size!=size: raise ValueError("surface size mismatch")
        if surface.opacity==0: continue
        layer=surface.image.convert("RGBA")
        if surface.opacity!=1:
            layer=layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda a:round(a*surface.opacity)))
        out=Image.alpha_composite(out,layer)
    return out
