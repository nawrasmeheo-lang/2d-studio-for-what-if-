"""Story-independent environment model."""
from dataclasses import dataclass, field
from math import isfinite

@dataclass(frozen=True)
class Layer:
    asset: str
    depth: float = 1.0
    offset: tuple = (0.0, 0.0)
    opacity: float = 1.0
    def __post_init__(self):
        if not isinstance(self.asset,str) or not self.asset: raise ValueError("asset required")
        if not isfinite(self.depth) or self.depth < 0: raise ValueError("invalid depth")
        if len(self.offset)!=2 or not all(isfinite(v) for v in self.offset): raise ValueError("invalid offset")
        if not isfinite(self.opacity) or not 0<=self.opacity<=1: raise ValueError("invalid opacity")

@dataclass(frozen=True)
class Environment:
    size: tuple
    layers: tuple
    anchors: dict = field(default_factory=dict)
    def __post_init__(self):
        if len(self.size)!=2 or any(type(v)!=int or v<=0 for v in self.size): raise ValueError("invalid size")
        if not all(isinstance(v,Layer) for v in self.layers): raise ValueError("invalid layers")
        for name,point in self.anchors.items():
            if not isinstance(name,str) or not name or len(point)!=2 or not all(isfinite(v) for v in point): raise ValueError("invalid anchor")
    def ordered_layers(self):
        return tuple(sorted(self.layers,key=lambda layer:layer.depth))
    def projected_layers(self,camera=(0.,0.)):
        if len(camera)!=2 or not all(isfinite(v) for v in camera): raise ValueError("invalid camera")
        return tuple((layer,(layer.offset[0]-camera[0]*layer.depth,layer.offset[1]-camera[1]*layer.depth)) for layer in self.ordered_layers())
