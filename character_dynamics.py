"""Deterministic secondary motion, balance and collision primitives."""
import math
from dataclasses import dataclass

def clamp(x,a,b): return max(a,min(b,x))
def spring(t,frequency=5.,damping=3.,velocity=1.):
    t=max(0.,t)
    return velocity*math.exp(-damping*t)*math.sin(frequency*t)/frequency

def secondary(frame,t,impulses=()):
    out=dict(frame)
    energy=sum(float(i.get("strength",1))*spring(t-i["time"],i.get("frequency",6),i.get("damping",3)) for i in impulses if t>=i["time"])
    out["hair_sway"]=.12*math.sin(t*2.1)+energy*.8
    out["cloth_sway"]=.08*math.sin(t*1.7+.8)+energy*.5
    out["torso_rotation"]=frame.get("torso_rotation",0)+energy*.08
    return out

def balance(points):
    """Horizontal correction estimate, not a rigid body simulation."""
    hip=points["hip"]
    feet=[points["foot_l"],points["foot_r"]]
    lo,hi=sorted(p[0] for p in feet)
    return clamp(hip[0],lo,hi)-hip[0]

@dataclass(frozen=True)
class Capsule:
    a: tuple
    b: tuple
    radius: float

def point_segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    q=dx*dx+dy*dy
    u=clamp(((p[0]-a[0])*dx+(p[1]-a[1])*dy)/q,0,1) if q else 0
    return math.hypot(p[0]-a[0]-u*dx,p[1]-a[1]-u*dy)

def segments_intersect(a,b,c,d):
    def cross(p,q,r): return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    o1,o2,o3,o4=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    if o1*o2<0 and o3*o4<0: return True
    def on(p,q,r): return abs(cross(p,q,r))<1e-9 and min(p[0],q[0])-1e-9<=r[0]<=max(p[0],q[0])+1e-9 and min(p[1],q[1])-1e-9<=r[1]<=max(p[1],q[1])+1e-9
    return on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)

def capsules_overlap(x,y):
    if segments_intersect(x.a,x.b,y.a,y.b): return True
    d=min(point_segment_distance(x.a,y.a,y.b),point_segment_distance(x.b,y.a,y.b),point_segment_distance(y.a,x.a,x.b),point_segment_distance(y.b,x.a,x.b))
    return d<=x.radius+y.radius

def attack_envelope(t,start,windup=.25,active=.15,recovery=.4):
    u=t-start
    if u<0: return 0.
    if u<windup: return -.25*u/windup
    u-=windup
    if u<active: return -.25+1.25*math.sin(u/active*math.pi/2)
    u-=active
    if u<recovery: return math.cos(u/recovery*math.pi/2)
    return 0.
