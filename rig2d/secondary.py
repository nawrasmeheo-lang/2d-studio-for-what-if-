"""Deterministic secondary motion and ground contact for automatic 2D characters."""
from dataclasses import dataclass
from math import isfinite,hypot,exp,sin,cos

def _point(p):
    if len(p)!=2 or not all(isfinite(v) for v in p):raise ValueError("invalid point")
    return tuple(p)

@dataclass(frozen=True)
class Spring:
    position:tuple
    velocity:tuple=(0.,0.)
    def __post_init__(self):
        _point(self.position);_point(self.velocity)

def spring_step(state,target,dt,frequency=8.,damping=1.):
    target=_point(target)
    if not all(isfinite(v) for v in (dt,frequency,damping)) or dt<0 or frequency<=0 or damping<=0:raise ValueError("invalid spring parameters")
    w=frequency;out=[];vel=[]
    for x,v,g in zip(state.position,state.velocity,target):
        y=x-g
        if abs(damping-1)<1e-7:
            e=exp(-w*dt);q=v+w*y;yy=e*(y+q*dt);vv=e*(v-w*q*dt)
        elif damping<1:
            wd=w*(1-damping*damping)**.5;e=exp(-damping*w*dt);a=damping*w;b=(v+a*y)/wd;c=cos(wd*dt);s=sin(wd*dt)
            yy=e*(y*c+b*s);vv=e*((-a*y+b*wd)*c+(-a*b-y*wd)*s)
        else:
            q=(damping*damping-1)**.5;r1=-w*(damping-q);r2=-w*(damping+q);a=(v-r2*y)/(r1-r2);b=y-a
            yy=a*exp(r1*dt)+b*exp(r2*dt);vv=r1*a*exp(r1*dt)+r2*b*exp(r2*dt)
        out.append(g+yy);vel.append(vv)
    return Spring(tuple(out),tuple(vel))

@dataclass(frozen=True)
class ChainState:
    points:tuple
    velocities:tuple

class SecondaryChain:
    def __init__(self,lengths,frequency=10.,damping=.85):
        if not lengths or any(not isfinite(x) or x<=0 for x in lengths):raise ValueError("invalid lengths")
        if not isfinite(frequency) or not isfinite(damping) or frequency<=0 or damping<=0:raise ValueError("invalid dynamics")
        self.lengths=tuple(lengths);self.frequency=frequency;self.damping=damping
    def rest(self,root,direction=(0.,1.)):
        root=_point(root);d=_point(direction);n=hypot(*d)
        if n<1e-9:raise ValueError("zero direction")
        points=[root]
        for length in self.lengths:
            p=points[-1];points.append((p[0]+d[0]/n*length,p[1]+d[1]/n*length))
        return ChainState(tuple(points),tuple((0.,0.) for _ in points))
    def step(self,state,root,direction,dt,wind=(0.,0.),gravity=(0.,30.)):
        root=_point(root);direction=_point(direction);wind=_point(wind);gravity=_point(gravity);n=hypot(*direction)
        if n<1e-9 or len(state.points)!=len(self.lengths)+1 or len(state.velocities)!=len(state.points):raise ValueError("invalid chain state")
        if not isfinite(dt) or dt<0:raise ValueError("invalid dt")
        count=max(1,int(dt/(1/120))+1);h=dt/count;points=list(state.points);vel=list(state.velocities)
        # Constant acceleration shifts the spring's equilibrium by F / omega^2.
        offset=(wind[0]/self.frequency+gravity[0]/self.frequency**2,wind[1]/self.frequency+gravity[1]/self.frequency**2)
        for _ in range(count):
            points[0]=root;vel[0]=(0.,0.)
            for i,length in enumerate(self.lengths,1):
                parent=points[i-1]
                target=(parent[0]+direction[0]/n*length+offset[0],parent[1]+direction[1]/n*length+offset[1])
                s=spring_step(Spring(points[i],vel[i]),target,h,self.frequency,self.damping)
                q=s.position;v=s.velocity
                dx,dy=q[0]-parent[0],q[1]-parent[1];distance=hypot(dx,dy)
                if distance<1e-9:dx,dy=direction[0]/n,direction[1]/n;distance=1.
                unit=(dx/distance,dy/distance);points[i]=(parent[0]+unit[0]*length,parent[1]+unit[1]*length)
                radial=v[0]*unit[0]+v[1]*unit[1];vel[i]=(v[0]-radial*unit[0],v[1]-radial*unit[1])
        return ChainState(tuple(points),tuple(vel))

@dataclass(frozen=True)
class FootLock:
    anchor:tuple|None=None
    planted:bool=False

    def __post_init__(self):
        if not isinstance(self.planted, bool):
            raise ValueError("planted must be a boolean")
        if self.anchor is not None:
            object.__setattr__(self, "anchor", _point(self.anchor))
        if self.planted != (self.anchor is not None):
            raise ValueError("a foot anchor must exist exactly while planted")

def lock_foot(state,foot,confidence,threshold=.65):
    if not isinstance(state, FootLock):
        raise TypeError("state must be a FootLock")
    foot=_point(foot)
    if (not isfinite(confidence) or not 0<=confidence<=1
            or not isfinite(threshold) or not 0<threshold<1):raise ValueError("invalid contact")
    planted=confidence>=threshold if not state.planted else confidence>=threshold*.55
    if planted:
        anchor=state.anchor if state.planted else foot
        return FootLock(anchor,True),anchor
    return FootLock(),foot

def balance_offset(left,right,weight,limit=12.):
    left=_point(left);right=_point(right)
    if not isfinite(weight) or not 0<=weight<=1 or not isfinite(limit) or limit<0:raise ValueError("invalid balance")
    target=left[0]*(1-weight)+right[0]*weight;midpoint=(left[0]+right[0])/2
    return max(-limit,min(limit,target-midpoint))
