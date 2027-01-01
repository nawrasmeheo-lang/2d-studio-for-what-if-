"""Universal, data-driven 2D scene specification."""
from dataclasses import dataclass, field
from math import isfinite
from .environment import Environment
from .motion_controller import MotionEvent
from .face_animation import ExpressionEvent
from .secondary_rig import ChainBinding
from .viseme_alignment import VISEME_SHAPES
from .prop_system import PropEvent
from .actor_ik import IKTargetEvent

def point(value):
    if len(value)!=2 or not all(isfinite(v) for v in value):
        raise ValueError("expected finite 2D point")
    return tuple(value)

@dataclass(frozen=True)
class Actor:
    id: str
    asset: str
    anchor: str
    scale: float = 1.0
    z: float = 1.0
    motion: tuple = ()
    face_events: tuple = ()
    chain_bindings: tuple = ()
    position: tuple | None = None
    phonemes: tuple = ()
    ik_events: tuple = ()
    attachment_points: dict = field(default_factory=dict)
    character_name: str | None = None
    def __post_init__(self):
        if not all(isinstance(v,str) and v for v in (self.id,self.asset,self.anchor)):
            raise ValueError("actor id, asset and anchor required")
        if not isfinite(self.scale) or self.scale<=0 or not isfinite(self.z):
            raise ValueError("invalid actor transform")
        if self.position is not None:
            object.__setattr__(self, "position", point(self.position))
        if not all(isinstance(event,MotionEvent) for event in self.motion):
            raise TypeError("actor motion must contain MotionEvent objects")
        if not all(isinstance(event,ExpressionEvent) for event in self.face_events):
            raise TypeError("actor face_events must contain ExpressionEvent objects")
        if not all(isinstance(binding,ChainBinding) for binding in self.chain_bindings):
            raise TypeError("actor chain_bindings must contain ChainBinding objects")
        if not all(isinstance(event, IKTargetEvent) for event in self.ik_events):
            raise TypeError("actor ik_events must contain IKTargetEvent objects")
        if self.character_name is not None and (
                not isinstance(self.character_name, str) or not self.character_name.strip()):
            raise ValueError("character_name must be a non-empty string")
        if not isinstance(self.attachment_points, dict):
            raise TypeError("attachment_points must be a mapping")
        for name, spec in self.attachment_points.items():
            if not isinstance(name, str) or not name or not isinstance(spec, (tuple, list)) or len(spec) != 2:
                raise ValueError("invalid actor attachment point")
            bone, offset = spec
            if not isinstance(bone, str) or not bone or not isinstance(offset, (tuple, list)) or len(offset) != 2:
                raise ValueError("invalid actor attachment bone or offset")
            if not all(isfinite(value) for value in offset):
                raise ValueError("invalid actor attachment offset")
        for cue in self.phonemes:
            if not isinstance(cue, dict) or not isinstance(cue.get("shape"), str):
                raise TypeError("actor phonemes must contain viseme cue objects")
            if cue["shape"] not in VISEME_SHAPES:
                raise ValueError("unknown viseme shape: " + cue["shape"])
            if (not isfinite(cue.get("start", -1)) or not isfinite(cue.get("end", -1))
                    or cue["start"] < 0 or cue["end"] <= cue["start"]):
                raise ValueError("invalid actor viseme timing")

@dataclass(frozen=True)
class CameraKey:
    time: float
    center: tuple
    zoom: float = 1.0
    def __post_init__(self):
        if not isfinite(self.time) or self.time<0: raise ValueError("invalid camera time")
        object.__setattr__(self,"center",point(self.center))
        if not isfinite(self.zoom) or self.zoom<=0: raise ValueError("invalid zoom")

@dataclass(frozen=True)
class Scene:
    environment: Environment
    duration: float
    actors: tuple = ()
    camera: tuple = ()
    metadata: dict = field(default_factory=dict)
    prop_events: tuple = ()
    def __post_init__(self):
        if not isinstance(self.environment,Environment): raise TypeError("environment required")
        if not isfinite(self.duration) or self.duration<=0: raise ValueError("invalid duration")
        if not all(isinstance(a,Actor) for a in self.actors): raise TypeError("invalid actor")
        if len({a.id for a in self.actors})!=len(self.actors): raise ValueError("duplicate actor")
        if any(a.anchor not in self.environment.anchors for a in self.actors): raise ValueError("unknown anchor")
        if not all(isinstance(k,CameraKey) for k in self.camera): raise TypeError("invalid camera key")
        if not all(isinstance(event, PropEvent) for event in self.prop_events): raise TypeError("invalid prop event")
        prop_ids = {prop.id for prop in self.environment.props}
        if any(event.prop_id not in prop_ids for event in self.prop_events): raise ValueError("prop event references unknown environment prop")
        if any(event.end > self.duration for event in self.prop_events): raise ValueError("prop event outside scene duration")
        if any(a.time>=b.time for a,b in zip(self.camera,self.camera[1:])): raise ValueError("camera keys must be ordered")
        if any(k.time>self.duration for k in self.camera): raise ValueError("camera key outside scene")
        for actor in self.actors:
            if any(event.end > self.duration for event in actor.motion):
                raise ValueError("actor motion event outside scene duration")
            if any(event.end > self.duration for event in actor.face_events):
                raise ValueError("actor face event outside scene duration")
            if any(cue["end"] > self.duration for cue in actor.phonemes):
                raise ValueError("actor viseme outside scene duration")
            if any(event.end > self.duration for event in actor.ik_events):
                raise ValueError("actor IK event outside scene duration")
