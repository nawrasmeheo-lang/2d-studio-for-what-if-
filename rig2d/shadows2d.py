"""Hard-edged 2D shadows from world-space line-segment occluders."""
from dataclasses import dataclass
from math import hypot,isfinite
from PIL import Image,ImageDraw

@dataclass(frozen=True)
class Occluder:
    start: tuple
    end: tuple
    def __post_init__(self):
        if any(len(p)!=2 or not all(isfinite(v) for v in p) for p in (self.start,self.end)):
            raise ValueError("invalid occluder")
        if self.start==self.end: raise ValueError("zero-length occluder")

def shadow_mask(viewport,camera,light,occluders,opacity=180):
    if not 0<=opacity<=255: raise ValueError("invalid opacity")
    w,h=viewport
    mask=Image.new("L",viewport,0)
    draw=ImageDraw.Draw(mask)
    lx,ly=light
    for segment in occluders:
        if not isinstance(segment,Occluder): raise TypeError("invalid occluder")
        a,b=segment.start,segment.end
        def extend(p):
            dx,dy=p[0]-lx,p[1]-ly
            d=hypot(dx,dy)
            if d<1e-9: return p
            k=4*hypot(w,h)/(d*camera.zoom)+2
            return p[0]+dx*k,p[1]+dy*k
        points=[camera.project(p,viewport) for p in (a,b,extend(b),extend(a))]
        draw.polygon(points,fill=opacity)
    return mask

def cast_shadows(frame,camera,light,occluders,opacity=180):
    from PIL import ImageChops
    rgba=frame.convert("RGBA")
    mask=shadow_mask(rgba.size,camera,light,occluders,opacity)
    rgb=ImageChops.multiply(rgba.convert("RGB"),ImageChops.invert(mask))
    rgb.putalpha(rgba.getchannel("A"))
    return rgb
