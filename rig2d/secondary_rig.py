"""Bone-bound secondary chains for textured character rigs."""
from dataclasses import dataclass
from math import cos,sin,isfinite
from .core import Transform,apply,inverse
from .secondary import SecondaryChain

@dataclass(frozen=True)
class ChainBinding:
    root:str
    bones:tuple
    lengths:tuple
    direction:tuple=(0.,1.)
    frequency:float=10.
    damping:float=.85
    def __post_init__(self):
        if not self.bones or len(self.bones)!=len(self.lengths):raise ValueError("chain size mismatch")
        if len(set(self.bones))!=len(self.bones) or self.root in self.bones:raise ValueError("duplicate chain bone")
        SecondaryChain(self.lengths,self.frequency,self.damping)

class SecondaryRig:
    def __init__(self,rig,bindings):
        self.rig=rig;self.bindings=tuple(bindings)
        used=set()
        for binding in self.bindings:
            if binding.root not in rig.bones:raise ValueError("unknown root")
            parent=binding.root
            for name in binding.bones:
                if name not in rig.bones or rig.bones[name].parent!=parent:raise ValueError("chain must follow hierarchy")
                if name in used:raise ValueError("overlapping chains")
                used.add(name);parent=name
    def step(self,pose,state,dt,wind=(0.,0.),gravity=(0.,30.)):
        if not isfinite(dt) or dt<0:raise ValueError("invalid dt")
        out=dict(pose);next_state=dict(state)
        for index,b in enumerate(self.bindings):
            world=self.rig.world(out);matrix=world[b.root]
            first=self.rig.bones[b.bones[0]].rest
            root=apply(matrix,(first.x,first.y))
            direction=(matrix[0]*b.direction[0]+matrix[1]*b.direction[1],matrix[3]*b.direction[0]+matrix[4]*b.direction[1])
            chain=SecondaryChain(b.lengths,b.frequency,b.damping)
            previous=state.get(index,chain.rest(root,direction))
            result=chain.step(previous,root,direction,dt,wind,gravity)
            next_state[index]=result
            parent=b.root
            for i,name in enumerate(b.bones):
                world=self.rig.world(out)
                parent_matrix=world[parent]
                a=apply(inverse(parent_matrix),result.points[i]);z=apply(inverse(parent_matrix),result.points[i+1])
                # Rest child offset defines bone axis. For terminal bones use next simulated segment.
                import math
                axis=self.rig.bones[b.bones[i+1]].rest if i+1<len(b.bones) else None
                if axis is None:
                    old=out.get(name,self.rig.bones[name].rest)
                    out[name]=Transform(a[0],a[1],old.rotation,old.sx,old.sy)
                else:
                    angle=math.atan2(z[1]-a[1],z[0]-a[0])-math.atan2(axis.y,axis.x)
                    old=out.get(name,self.rig.bones[name].rest)
                    out[name]=Transform(a[0],a[1],angle,old.sx,old.sy)
                parent=name
        return out,next_state
