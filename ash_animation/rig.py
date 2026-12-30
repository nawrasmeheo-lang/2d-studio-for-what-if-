"""Hierarchical 2D skeleton, in screen coordinates (y grows downward)."""
from dataclasses import dataclass
from math import sin, cos, radians
from typing import Optional

@dataclass(frozen=True)
class Segment:
    parent: Optional[str]
    length: float
    angle: float
    width: float = 5

@dataclass(frozen=True)
class Rig:
    parts: dict
    def joints(self, angles=None, root=(0,0), facing=1):
        angles = angles or {}
        out = {}
        def visit(name, trail=()):
            if name in out: return out[name]
            if name in trail: raise ValueError("cyclic rig")
            p = self.parts[name]
            start, inherited = visit(p.parent, trail+(name,))[1:] if p.parent else (root,0)
            a = inherited + p.angle + angles.get(name,0)
            end = (start[0]+facing*p.length*sin(radians(a)), start[1]-p.length*cos(radians(a)))
            out[name] = (start,end,a)
            return out[name]
        for name in self.parts: visit(name)
        return out

def human(scale=1):
    s=lambda n:n*scale
    return Rig({
      "torso":Segment(None,s(58),0,s(9)),
      "head":Segment("torso",s(25),0,s(20)),
      "upper_arm_l":Segment("torso",s(28),150,s(7)),
      "forearm_l":Segment("upper_arm_l",s(25),-20,s(5)),
      "upper_arm_r":Segment("torso",s(28),210,s(7)),
      "forearm_r":Segment("upper_arm_r",s(25),20,s(5)),
      "thigh_l":Segment(None,s(36),165,s(9)),
      "shin_l":Segment("thigh_l",s(34),15,s(6)),
      "thigh_r":Segment(None,s(36),195,s(9)),
      "shin_r":Segment("thigh_r",s(34),-15,s(6)),
    })
