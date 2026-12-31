"""Soft shadow masks with explicit feather radius."""
from math import isfinite
from PIL import ImageFilter,ImageChops
from .shadows2d import shadow_mask

def soft_shadow_mask(viewport,camera,light,occluders,opacity=180,feather=8.):
    if not isfinite(feather) or feather<0: raise ValueError("invalid feather")
    mask=shadow_mask(viewport,camera,light,occluders,opacity)
    return mask if feather==0 else mask.filter(ImageFilter.GaussianBlur(feather))

def cast_soft_shadows(frame,camera,light,occluders,opacity=180,feather=8.):
    rgba=frame.convert("RGBA")
    mask=soft_shadow_mask(rgba.size,camera,light,occluders,opacity,feather)
    rgb=ImageChops.multiply(rgba.convert("RGB"),ImageChops.invert(mask).convert("RGB"))
    rgb.putalpha(rgba.getchannel("A"))
    return rgb
