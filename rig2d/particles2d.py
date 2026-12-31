"""Seeded stateless particles; arbitrary frame order is reproducible."""
from dataclasses import dataclass
from math import isfinite
from random import Random
from PIL import Image,ImageDraw

@dataclass(frozen=True)
class ParticleStyle:
    kind: str = "dust"
    count: int = 100
    seed: int = 0
    color: tuple = (210,215,225)
    def __post_init__(self):
        if self.kind not in ("dust","rain","snow","embers"): raise ValueError("invalid kind")
        if type(self.count) is not int or not 0<=self.count<=100000: raise ValueError("invalid count")
        if len(self.color)!=3 or any(type(v) is not int or not 0<=v<=255 for v in self.color): raise ValueError("invalid color")

def render_particles(size,time,style=ParticleStyle()):
    w,h=size
    if w<=0 or h<=0 or not isfinite(time): raise ValueError("invalid frame")
    out=Image.new("RGBA",size)
    draw=ImageDraw.Draw(out)
    rng=Random(style.seed)
    velocities={"dust":(12,-5),"rain":(-45,420),"snow":(12,65),"embers":(10,-100)}
    vx,vy=velocities[style.kind]
    for _ in range(style.count):
        x=rng.random()*w; y=rng.random()*h
        speed=rng.uniform(.5,1.5)
        x=(x+time*vx*speed)%w; y=(y+time*vy*speed)%h
        a=rng.randrange(50,201)
        color=style.color+(a,)
        if style.kind=="rain":
            draw.line((x,y,x-vx*.025,y-vy*.025),fill=color,width=1)
        else:
            radius=rng.uniform(.5,2.5)
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=color)
    return out
