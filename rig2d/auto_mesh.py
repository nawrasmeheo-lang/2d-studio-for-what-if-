"""Automatic texture meshing and bone weighting for Rig2D."""
from math import hypot
from .core import Vertex, Skin, apply

def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    d=dx*dx+dy*dy
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0.
    return hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

def bone_segments(rig):
    """Use parent-to-child rest positions as each bone's influence segment."""
    origins={n:apply(m,(0,0)) for n,m in rig.bind.items()}
    return {n:(origins[b.parent] if b.parent is not None else origins[n],origins[n]) for n,b in rig.bones.items()}

def auto_weights(point,segments,limit=4,falloff=2.,epsilon=1e-4):
    if limit<1 or falloff<=0 or epsilon<=0: raise ValueError("invalid weighting parameters")
    if not segments: raise ValueError("no bone segments")
    ds=sorted((segment_distance(point,a,b),n) for n,(a,b) in segments.items())
    if ds[0][0]<=epsilon:
        exact=[n for d,n in ds if d<=epsilon][:limit]
        return tuple((n,1/len(exact)) for n in exact)
    chosen=ds[:limit]
    base=chosen[0][0]
    raw=[(n,(base/d)**falloff) for d,n in chosen]
    total=sum(w for _,w in raw)
    return tuple((n,w/total) for n,w in raw)

def grid_skin(texture,rig,step=8,threshold=8,limit=4):
    """Build a regular mesh over alpha bounds; retain cells containing alpha."""
    if not isinstance(step,int) or step<1: raise ValueError("step must be positive integer")
    if not 0<=threshold<=255: raise ValueError("invalid alpha threshold")
    alpha=texture.convert("RGBA").getchannel("A")
    mask=alpha.point(lambda x:255 if x>threshold else 0)
    box=mask.getbbox()
    if box is None: return Skin([],[])
    left,top,right,bottom=box
    xs=list(range(left,right,step))+[right]
    ys=list(range(top,bottom,step))+[bottom]
    segments=bone_segments(rig)
    vertices=[]; triangles=[]; indices={}
    def vertex(x,y):
        key=(x,y)
        if key not in indices:
            indices[key]=len(vertices)
            vertices.append(Vertex(key,auto_weights(key,segments,limit)))
        return indices[key]
    for y0,y1 in zip(ys,ys[1:]):
        for x0,x1 in zip(xs,xs[1:]):
            if not mask.crop((x0,y0,x1,y1)).getbbox(): continue
            a,b,c,d=vertex(x0,y0),vertex(x1,y0),vertex(x1,y1),vertex(x0,y1)
            triangles.extend(((a,b,c),(a,c,d)))
    skin=Skin(vertices,triangles)
    skin.validate(rig)
    return skin
