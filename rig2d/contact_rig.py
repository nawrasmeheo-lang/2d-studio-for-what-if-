"""World-space stance locking and two-link leg IK for textured rigs."""
from dataclasses import dataclass
from math import atan2,hypot,sin,pi,isclose
from .core import Transform,apply,inverse
from .ik import solve
from .secondary import FootLock,lock_foot

@dataclass(frozen=True)
class LegBinding:
    upper:str
    lower:str
    foot:str
    side:int=1
    bend:int=1
    def __post_init__(self):
        if self.side not in (-1,1) or self.bend not in (-1,1):raise ValueError("invalid leg side")

class ContactRig:
    def __init__(self,rig,bindings):
        self.rig=rig;self.bindings=tuple(bindings)
        for b in self.bindings:
            if any(n not in rig.bones for n in (b.upper,b.lower,b.foot)):raise ValueError("missing leg bone")
            if rig.bones[b.lower].parent!=b.upper or rig.bones[b.foot].parent!=b.lower:raise ValueError("invalid leg hierarchy")
            for n in (b.lower,b.foot):
                t=rig.bones[n].rest
                if hypot(t.x,t.y)<1e-8:raise ValueError("zero length leg")
    def step(self,pose,state,confidence):
        out=dict(pose);next_state={}
        for i,b in enumerate(self.bindings):
            world=self.rig.world(out);upper=self.rig.bones[b.upper];lower=self.rig.bones[b.lower].rest;foot=self.rig.bones[b.foot].rest
            parent=world[upper.parent] if upper.parent is not None else (1,0,0,0,1,0,0,0,1)
            root=apply(parent,(out[b.upper].x,out[b.upper].y))
            ankle=apply(world[b.foot],(0,0))
            lock,target=lock_foot(state.get(i,FootLock()),ankle,confidence.get(b.side,0.))
            next_state[i]=lock
            if not lock.planted:continue
            inv_parent=inverse(parent);a=apply(inv_parent,root);z=apply(inv_parent,target)
            old=out[b.upper];low=out[b.lower]
            if not isclose(abs(old.sx),abs(old.sy),abs_tol=1e-8) or not isclose(abs(low.sx),abs(low.sy),abs_tol=1e-8):raise ValueError("leg IK requires uniform local scale")
            knee,end=solve(a,z,hypot(lower.x,lower.y)*abs(old.sx),hypot(foot.x,foot.y)*abs(old.sx*low.sx),b.bend)
            angle=atan2(knee[1]-a[1],knee[0]-a[0])-atan2(lower.y*old.sy,lower.x*old.sx)
            upper_local=Transform(old.x,old.y,angle,old.sx,old.sy)
            out[b.upper]=upper_local
            # end is in the parent's local coordinates; transform it by the
            # inverse upper-local matrix, not the world matrix.
            local_end=apply(inverse(upper_local.matrix()),end)
            angle=atan2(local_end[1]-lower.y,local_end[0]-lower.x)-atan2(foot.y*low.sy,foot.x*low.sx)
            out[b.lower]=Transform(lower.x,lower.y,angle,low.sx,low.sy)
        return out,next_state

def gait_contacts(t,events):
    walk=run=jump=0.
    for e in events:
        if e.name=="walk":walk=max(walk,e.weight(t))
        elif e.name=="run":run=max(run,e.weight(t))
        elif e.name=="jump":jump=max(jump,e.weight(t))
    active=max(walk,run);phase=2*pi*t*(1.5+1.2*run)
    return {side:active*max(0.,min(1.,.5-side*sin(phase)*1.5))*(1-jump) for side in (-1,1)}
