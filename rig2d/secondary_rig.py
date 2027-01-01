"""Deterministic bone-bound secondary motion for textured character rigs."""
from dataclasses import dataclass
from math import atan2,hypot,isfinite
from .core import Transform,apply,inverse,mul
from .secondary import SecondaryChain

def _vector(m,v):
    return (m[0]*v[0]+m[1]*v[1],m[3]*v[0]+m[4]*v[1])

@dataclass(frozen=True)
class ChainBinding:
    root:str
    bones:tuple
    lengths:tuple
    direction:tuple=(0.,1.)
    frequency:float=10.
    damping:float=.85
    def __post_init__(self):
        if not isinstance(self.root, str) or not self.root:
            raise ValueError("chain root must be a non-empty bone name")
        if not self.bones or not all(isinstance(n, str) and n for n in self.bones):
            raise ValueError("chain bones must be non-empty bone names")
        if len(self.bones) != len(self.lengths):
            raise ValueError("chain size mismatch")
        if len(set(self.bones)) != len(self.bones) or self.root in self.bones:
            raise ValueError("duplicate chain bone")
        if (not isinstance(self.direction, (tuple, list)) or len(self.direction) != 2
                or not all(isfinite(x) for x in self.direction)
                or hypot(*self.direction) < 1e-9):
            raise ValueError("invalid direction")
        SecondaryChain(self.lengths, self.frequency, self.damping)

class SecondaryRig:
    def __init__(self,rig,bindings):
        self.rig=rig;self.bindings=tuple(bindings);self.chains=[];used=set()
        for b in self.bindings:
            if b.root not in rig.bones or b.root in used:raise ValueError("unknown or simulated root")
            parent=b.root
            for name in b.bones:
                if name not in rig.bones or rig.bones[name].parent!=parent:raise ValueError("chain must follow hierarchy")
                if name in used:raise ValueError("overlapping chains")
                used.add(name);parent=name
            for name in b.bones[1:]:
                rest=rig.bones[name].rest
                if hypot(rest.x,rest.y)<1e-9:raise ValueError("zero length rest segment")
            self.chains.append(SecondaryChain(b.lengths,b.frequency,b.damping))

    def step(self,pose,state,dt,wind=(0.,0.),gravity=(0.,30.)):
        if not isfinite(dt) or dt<0:raise ValueError("invalid dt")
        out=dict(pose);next_state={}
        for index,(b,chain) in enumerate(zip(self.bindings,self.chains)):
            root_matrix=self.rig.world(out)[b.root]
            first=self.rig.bones[b.bones[0]].rest
            root=apply(root_matrix,(first.x,first.y))
            direction=_vector(root_matrix,b.direction)
            previous=state.get(index,chain.rest(root,direction))
            result=chain.step(previous,root,direction,dt,wind,gravity)
            next_state[index]=result
            parent_matrix=root_matrix
            for i,name in enumerate(b.bones):
                inv=inverse(parent_matrix)
                a=apply(inv,result.points[i]);z=apply(inv,result.points[i+1])
                rest=self.rig.bones[name].rest
                if len(b.bones)==1:
                    axis=b.direction
                elif i+1<len(b.bones):
                    child=self.rig.bones[b.bones[i+1]].rest
                    axis=(child.x,child.y)
                else:
                    axis=(rest.x,rest.y)
                old=out.get(name,rest)
                reference=(axis[0]*old.sx,axis[1]*old.sy)
                desired=(z[0]-a[0],z[1]-a[1])
                if hypot(*reference)<1e-9 or hypot(*desired)<1e-9:raise ValueError("degenerate chain orientation")
                rotation=atan2(desired[1],desired[0])-atan2(reference[1],reference[0])
                local=Transform(a[0],a[1],rotation,old.sx,old.sy)
                out[name]=local
                parent_matrix=mul(parent_matrix,local.matrix())
        return out,next_state
