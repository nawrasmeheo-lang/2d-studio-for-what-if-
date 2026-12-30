"""Hierarchical affine rigging and linear blend skinning (no graphics dependency)."""
from dataclasses import dataclass
from math import cos, sin, pi, isfinite
from typing import Optional

def mul(a,b):
    return tuple(sum(a[r*3+k]*b[k*3+c] for k in range(3)) for r in range(3) for c in range(3))
def apply(m,p):
    x,y=p
    return (m[0]*x+m[1]*y+m[2],m[3]*x+m[4]*y+m[5])
def inverse(m):
    d=m[0]*m[4]-m[1]*m[3]
    if abs(d)<1e-10: raise ValueError("singular transform")
    a,b,c,d0,e,f=m[:6]
    return (e/d,-b/d,(b*f-e*c)/d,-d0/d,a/d,(d0*c-a*f)/d,0,0,1)
def angle(a,b,t):
    return a+((b-a+pi)%(2*pi)-pi)*t
@dataclass(frozen=True)
class Transform:
    x:float=0
    y:float=0
    rotation:float=0
    sx:float=1
    sy:float=1
    def matrix(self):
        c,s=cos(self.rotation),sin(self.rotation)
        return (c*self.sx,-s*self.sy,self.x,s*self.sx,c*self.sy,self.y,0,0,1)
    def blend(self,other,t):
        return Transform(self.x+(other.x-self.x)*t,self.y+(other.y-self.y)*t,angle(self.rotation,other.rotation,t),self.sx+(other.sx-self.sx)*t,self.sy+(other.sy-self.sy)*t)
@dataclass(frozen=True)
class Bone:
    name:str
    parent:Optional[str]
    rest:Transform
class Rig:
    def __init__(self,bones):
        self.bones={b.name:b for b in bones}
        if len(self.bones)!=len(bones): raise ValueError("duplicate bone")
        self.order=[]; active=set()
        def visit(n):
            if n in active: raise ValueError("bone cycle")
            if n in self.order:return
            if n not in self.bones:raise ValueError("missing parent "+n)
            active.add(n)
            p=self.bones[n].parent
            if p is not None:visit(p)
            active.remove(n);self.order.append(n)
        for n in self.bones:visit(n)
        self.bind=self.world({})
        self.bind_inverse={n:inverse(m) for n,m in self.bind.items()}
    def world(self,pose):
        unknown=set(pose)-set(self.bones)
        if unknown:raise ValueError("unknown bones "+str(unknown))
        out={}
        for n in self.order:
            b=self.bones[n];local=pose.get(n,b.rest).matrix()
            out[n]=mul(out[b.parent],local) if b.parent is not None else local
        return out
@dataclass(frozen=True)
class Vertex:
    point:tuple
    weights:tuple
@dataclass
class Skin:
    vertices:list
    triangles:list
    def validate(self,rig):
        for v in self.vertices:
            if len(v.point)!=2 or not all(isfinite(z) for z in v.point):raise ValueError("invalid point")
            if not v.weights or any(n not in rig.bones or not isfinite(w) or w<0 for n,w in v.weights) or sum(w for _,w in v.weights)<=0:raise ValueError("invalid weights")
        for t in self.triangles:
            if len(t)!=3 or len(set(t))!=3 or any(i<0 or i>=len(self.vertices) for i in t):raise ValueError("invalid triangle")
    def deform(self,rig,pose):
        self.validate(rig)
        world=rig.world(pose)
        matrices={n:mul(world[n],rig.bind_inverse[n]) for n in rig.order}
        out=[]
        for v in self.vertices:
            total=sum(w for _,w in v.weights);x=y=0.
            for n,w in v.weights:
                a,b=apply(matrices[n],v.point)
                x+=a*w/total;y+=b*w/total
            out.append((x,y))
        return out
