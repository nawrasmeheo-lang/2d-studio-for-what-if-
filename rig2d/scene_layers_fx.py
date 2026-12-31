"""Compose arbitrary character, background and effects surfaces by depth."""
from dataclasses import dataclass
from .depth_compositor import Surface,composite_depth
from .soft_shadows import soft_shadow_mask
from PIL import Image

@dataclass(frozen=True)
class SoftShadowSurface:
    light: tuple
    occluders: tuple
    depth: float
    opacity: int = 180
    feather: float = 8.

def shadow_surface(size,camera,shadow):
    mask=soft_shadow_mask(size,camera,shadow.light,shadow.occluders,shadow.opacity,shadow.feather)
    layer=Image.new("RGBA",size,(0,0,0,0))
    layer.putalpha(mask)
    return Surface(layer,shadow.depth)

def render_layered_fx(size,surfaces,camera,shadows=(),background=(0,0,0,0)):
    layers=list(surfaces)
    layers.extend(shadow_surface(size,camera,s) for s in shadows)
    return composite_depth(size,layers,background)
