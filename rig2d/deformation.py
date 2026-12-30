"""Mesh deformation diagnostics and optional anti-foldover pose limiting."""
from dataclasses import dataclass
from math import hypot,isfinite
from .core import Transform

def area(a,b,c):
    return ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2

@dataclass(frozen=True)
class MeshReport:
    inverted:tuple
    collapsed:tuple
    stretched:tuple
    @property
    def valid(self): return not (self.inverted or self.collapsed)

def inspect_mesh(skin,points,min_ratio=.03,max_stretch=8):
    if len(points)!=len(skin.vertices): raise ValueError("point count mismatch")
    if not 0<=min_ratio<1 or max_stretch<=1: raise ValueError("invalid limits")
    if any(len(p)!=2 or not all(isfinite(v) for v in p) for p in points): raise ValueError("invalid points")
    inverted=[]; collapsed=[]; stretched=[]
    for i,t in enumerate(skin.triangles):
        rest=area(*(skin.vertices[j].point for j in t))
        if abs(rest)<1e-12: collapsed.append(i);continue
        ratio=area(*(points[j] for j in t))/rest
        if ratio<0: inverted.append(i)
        elif ratio<=min_ratio: collapsed.append(i)
        if abs(ratio)>max_stretch: stretched.append(i)
    return MeshReport(tuple(inverted),tuple(collapsed),tuple(stretched))

def safe_deform(skin,rig,pose,iterations=16,min_ratio=.03,max_stretch=8):
    """Backtrack toward rest pose if target folds the mesh. Returns points, accepted fraction, report."""
    if not 1<=iterations<=40: raise ValueError("invalid iterations")
    unknown=set(pose)-set(rig.bones)
    if unknown: raise ValueError("unknown bones: "+str(unknown))
    def sample(t):
        mixed={n:rig.bones[n].rest.blend(v,t) for n,v in pose.items()}
        points=skin.deform(rig,mixed)
        return points,inspect_mesh(skin,points,min_ratio,max_stretch)
    points,report=sample(1.)
    if report.valid and not report.stretched:return points,1.,report
    base,base_report=sample(0.)
    if not base_report.valid or base_report.stretched:raise ValueError("invalid rest mesh")
    # Scan from rest to locate first unsafe interval; deformation validity is not globally monotone.
    previous=0.
    for i in range(1,iterations+1):
        t=i/iterations
        candidate,rep=sample(t)
        if not rep.valid or rep.stretched:
            lo,hi=previous,t
            for _ in range(iterations):
                mid=(lo+hi)/2
                q,r=sample(mid)
                if r.valid and not r.stretched:lo=mid;base,base_report=q,r
                else:hi=mid
            return base,lo,base_report
        previous=t;base,base_report=candidate,rep
    return base,previous,base_report
