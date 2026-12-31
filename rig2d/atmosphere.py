"""Deterministic procedural screen-space atmosphere."""
from dataclasses import dataclass
from math import isfinite
from random import Random
from PIL import Image,ImageDraw,ImageFilter

@dataclass(frozen=True)
class Atmosphere:
    seed: int = 0
    density: float = .15
    color: tuple = (180,190,205)
    speed: tuple = (8.,-3.)
    def __post_init__(self):
        if not isfinite(self.density) or not 0<=self.density<=1: raise ValueError("invalid density")
        if len(self.color)!=3 or any(type(v) is not int or not 0<=v<=255 for v in self.color): raise ValueError("invalid color")
        if len(self.speed)!=2 or not all(isfinite(v) for v in self.speed): raise ValueError("invalid speed")

def render_fog(size,time,config=Atmosphere()):
    w,h=size
    if w<=0 or h<=0 or not isfinite(time): raise ValueError("invalid frame")
    out=Image.new("RGBA",size)
    if not config.density: return out
    rng=Random(config.seed)
    draw=ImageDraw.Draw(out)
    count=max(1,int(30*config.density))
    for _ in range(count):
        radius=rng.uniform(.15,.55)*max(w,h)
        x=(rng.uniform(-radius,w+radius)+time*config.speed[0])%(w+2*radius)-radius
        y=(rng.uniform(-radius,h+radius)+time*config.speed[1])%(h+2*radius)-radius
        alpha=int(rng.uniform(15,80)*config.density)
        draw.ellipse((x-radius,y-radius*.5,x+radius,y+radius*.5),fill=config.color+(alpha,))
    return out.filter(ImageFilter.GaussianBlur(max(1,min(w,h)/25)))
