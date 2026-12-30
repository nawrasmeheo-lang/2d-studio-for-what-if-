"""Procedural organic SVG limb geometry. Independent of rendering backend."""
from dataclasses import dataclass
from math import hypot, atan2, sin, cos

def mix(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def ease(t):
    t=max(0.,min(1.,t)); return t*t*(3-2*t)
def fmt(p): return f'{p[0]:.2f} {p[1]:.2f}'
def ribbon(a,b,r1,r2):
    dx,dy=b[0]-a[0],b[1]-a[1]; d=hypot(dx,dy)
    if d<1e-6: raise ValueError('zero length bone')
    ux,uy=dx/d,dy/d
    def offset(p,n,s): return (p[0]-uy*n+ux*s,p[1]+ux*n+uy*s)
    a1,a2=offset(a,r1,0),offset(a,-r1,0)
    b1,b2=offset(b,r2,0),offset(b,-r2,0)
    c1,c2=offset(a,r1,d*.42),offset(b,r2,-d*.38)
    c3,c4=offset(b,-r2,-d*.38),offset(a,-r1,d*.42)
    return f'M{fmt(a1)} C{fmt(c1)} {fmt(c2)} {fmt(b1)} Q{fmt(offset(b,0,r2*.45))} {fmt(b2)} C{fmt(c3)} {fmt(c4)} {fmt(a2)} Q{fmt(offset(a,0,-r1*.45))} {fmt(a1)}Z'
def hand(wrist,angle,spread=1):
    x,y=wrist; c,s=cos(angle),sin(angle)
    def tx(a,b): return (x+c*a-s*b,y+s*a+c*b)
    pts=[tx(-3,-5),tx(8,-5),tx(14,-8*spread),tx(16,-6*spread),tx(12,-1),tx(19,-2*spread),tx(20,1),tx(12,3),tx(17,5*spread),tx(15,8*spread),tx(8,6),tx(2,5),tx(-3,4)]
    return 'M'+' L'.join(fmt(q) for q in pts)+'Z'
@dataclass(frozen=True)
class Pose:
    head:tuple; shoulder:tuple; hip:tuple
    rear_elbow:tuple; rear_wrist:tuple; elbow:tuple; wrist:tuple
    rear_knee:tuple; rear_foot:tuple; knee:tuple; foot:tuple
    @classmethod
    def blend(cls,a,b,t):
        t=ease(t)
        return cls(*(mix(getattr(a,k),getattr(b,k),t) for k in cls.__dataclass_fields__))
IDLE=Pose((0,-125),(0,-85),(0,-35),(-34,-67),(-50,-35),(38,-64),(55,-38),(-30,-18),(-44,0),(28,-18),(43,0))
TALK=Pose((0,-125),(0,-85),(0,-35),(-34,-67),(-50,-35),(40,-66),(65,-82),(-30,-18),(-44,0),(28,-18),(43,0))
SIT=Pose((0,-125),(0,-85),(0,-35),(-34,-62),(-52,-42),(39,-67),(66,-77),(-39,-32),(-75,-18),(37,-31),(74,-12))
def motion(t):
    cycle=t%4
    if cycle<1: return Pose.blend(IDLE,TALK,cycle)
    if cycle<2: return Pose.blend(TALK,SIT,cycle-1)
    if cycle<3: return Pose.blend(SIT,TALK,cycle-2)
    return Pose.blend(TALK,IDLE,cycle-3)
