"""Deterministic CPU textured mesh skinning, independent of any game engine."""
from dataclasses import dataclass
from math import isfinite
from PIL import Image

@dataclass(frozen=True)
class Vertex:
    uv: tuple
    weights: tuple

def deform(v, rest, pose):
    total=sum(w for _,w in v.weights)
    if total<=0 or any(w<0 for _,w in v.weights): raise ValueError('invalid weights')
    return tuple(sum((v.uv[i]+pose[k][i]-rest[k][i])*w/total for k,w in v.weights) for i in (0,1))

def bary(p,a,b,c):
    d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(d)<1e-9: return None
    u=((b[1]-c[1])*(p[0]-c[0])+(c[0]-b[0])*(p[1]-c[1]))/d
    v=((c[1]-a[1])*(p[0]-c[0])+(a[0]-c[0])*(p[1]-c[1]))/d
    return u,v,1-u-v

def render(texture,vertices,triangles,rest,pose,size,quality=2):
    if not 1<=quality<=4 or min(size)<=0: raise ValueError('invalid render size or quality')
    w,h=size; texture=texture.convert('RGBA'); tex=texture.load()
    dst=[deform(v,rest,pose) for v in vertices]
    out=Image.new('RGBA',(w*quality,h*quality)); px=out.load()
    for tri in triangles:
        if len(tri)!=3 or len(set(tri))!=3 or any(i<0 or i>=len(vertices) for i in tri): raise ValueError('invalid triangle')
        a,b,c=[tuple(z*quality for z in dst[i]) for i in tri]
        uv=[vertices[i].uv for i in tri]
        for y in range(max(0,int(min(a[1],b[1],c[1]))),min(h*quality-1,int(max(a[1],b[1],c[1])))+1):
            for x in range(max(0,int(min(a[0],b[0],c[0]))),min(w*quality-1,int(max(a[0],b[0],c[0])))+1):
                q=bary((x+.5,y+.5),a,b,c)
                if q is None or min(q)<-1e-9: continue
                u=sum(q[i]*uv[i][0] for i in range(3)); v=sum(q[i]*uv[i][1] for i in range(3))
                px[x,y]=tex[max(0,min(texture.width-1,round(u))),max(0,min(texture.height-1,round(v)))]
    return out.resize(size,Image.Resampling.LANCZOS) if quality>1 else out

def composite(canvas,layers):
    out=canvas.convert('RGBA').copy()
    for layer in layers: out.alpha_composite(layer)
    return out

def validate(vertices,triangles,rest):
    errors=[]
    for i,v in enumerate(vertices):
        if len(v.uv)!=2 or not all(isfinite(x) for x in v.uv): errors.append(f'vertex {i}: invalid uv')
        if not v.weights or any(k not in rest or w<0 or not isfinite(w) for k,w in v.weights) or sum(w for _,w in v.weights)<=0: errors.append(f'vertex {i}: invalid weights')
    for i,t in enumerate(triangles):
        if len(t)!=3 or len(set(t))!=3 or any(j<0 or j>=len(vertices) for j in t): errors.append(f'triangle {i}: invalid indices')
    return errors
