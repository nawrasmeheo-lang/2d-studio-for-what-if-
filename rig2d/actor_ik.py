"""Deterministic, timeline-driven two-bone IK and bone attachment helpers."""
from dataclasses import dataclass
from math import atan2, hypot, isfinite, pi
from .core import Transform, apply
from .ik import solve


@dataclass(frozen=True)
class IKTargetEvent:
    start: float
    end: float
    root: str
    mid: str
    tip: str
    target: tuple
    target_end: tuple | None = None
    bend: int = 1
    strength: float = 1.0
    fade_in: float = 0.08
    fade_out: float = 0.08
    priority: int = 0
    space: str = "rig"

    def __post_init__(self):
        values = (self.start, self.end, self.strength, self.fade_in, self.fade_out)
        if not all(isfinite(v) for v in values) or self.start < 0 or self.end <= self.start:
            raise ValueError("invalid IK event timing")
        if not 0 <= self.strength <= 1 or self.fade_in < 0 or self.fade_out < 0:
            raise ValueError("invalid IK event strength or fades")
        for point in (self.target, self.target_end):
            if point is not None and (len(point) != 2 or not all(isfinite(v) for v in point)):
                raise ValueError("IK target must be a finite 2D point")
        if not all(isinstance(n, str) and n for n in (self.root, self.mid, self.tip)):
            raise ValueError("IK chain bone names are required")
        if len({self.root, self.mid, self.tip}) != 3:
            raise ValueError("IK chain bones must be unique")
        if self.bend not in (-1, 1):
            raise ValueError("IK bend must be -1 or 1")
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise ValueError("IK priority must be an integer")
        if self.space not in ("rig", "world"):
            raise ValueError("IK target space must be rig or world")


@dataclass(frozen=True)
class IKResult:
    pose: dict
    target: tuple
    endpoint: tuple
    reachable: bool
    weight: float


def _point(matrix):
    return matrix[2], matrix[5]


def _angle(a, b):
    return atan2(b[1] - a[1], b[0] - a[0])


def solve_chain(rig, pose, root, mid, tip, target, bend=1, weight=1.0):
    """Aim a 2-bone chain at a world-space target while preserving bone lengths."""
    if root not in rig.bones or mid not in rig.bones or tip not in rig.bones:
        raise ValueError("IK chain references an unknown bone")
    if rig.bones[mid].parent != root or rig.bones[tip].parent != mid:
        raise ValueError("IK bones must form a direct parent-child chain")
    if len(target) != 2 or not all(isfinite(v) for v in target):
        raise ValueError("invalid IK target")
    if bend not in (-1, 1) or not isfinite(weight) or not 0 <= weight <= 1:
        raise ValueError("invalid IK bend or weight")
    out = {name: pose.get(name, bone.rest) for name, bone in rig.bones.items()}
    world = rig.world(out)
    a, b, c = (_point(world[name]) for name in (root, mid, tip))
    l1, l2 = hypot(b[0]-a[0], b[1]-a[1]), hypot(c[0]-b[0], c[1]-b[1])
    if l1 <= 1e-8 or l2 <= 1e-8:
        raise ValueError("IK chain has a zero-length segment")
    distance = hypot(target[0]-a[0], target[1]-a[1])
    reachable = abs(l1-l2) <= distance <= l1+l2
    elbow, _ = solve(a, target, l1, l2, bend)
    root_delta = _angle(a, elbow) - _angle(a, b)
    root_delta = (root_delta + pi) % (2*pi) - pi
    current = out[root]
    out[root] = Transform(current.x, current.y, current.rotation + root_delta*weight,
                          current.sx, current.sy)
    world = rig.world(out)
    b, c = _point(world[mid]), _point(world[tip])
    mid_delta = _angle(b, target) - _angle(b, c)
    mid_delta = (mid_delta + pi) % (2*pi) - pi
    current = out[mid]
    out[mid] = Transform(current.x, current.y, current.rotation + mid_delta*weight,
                         current.sx, current.sy)
    endpoint = _point(rig.world(out)[tip])
    return IKResult(out, tuple(target), endpoint, reachable, weight)


def _event_weight(event, time):
    if not event.start <= time < event.end:
        return 0.0
    duration = event.end - event.start
    fi = min(1.0, (time-event.start)/event.fade_in) if event.fade_in else 1.0
    fo = min(1.0, (event.end-time)/event.fade_out) if event.fade_out else 1.0
    # Smoothstep fades avoid a visible snap at the beginning/end of a reach.
    fi = fi*fi*(3-2*fi)
    fo = fo*fo*(3-2*fo)
    return event.strength * min(fi, fo)


def sample_ik_targets(rig, pose, events, time):
    """Apply active IK events in stable priority/start order; safe for random seeks."""
    if not isfinite(time) or time < 0:
        raise ValueError("invalid IK sample time")
    out = dict(pose)
    results = []
    active = sorted((event for event in events if _event_weight(event, time) > 0),
                    key=lambda event: (event.priority, event.start))
    for event in active:
        u = (time-event.start)/(event.end-event.start)
        target = event.target
        if event.target_end is not None:
            target = tuple(a+(b-a)*u for a, b in zip(event.target, event.target_end))
        result = solve_chain(rig, out, event.root, event.mid, event.tip,
                             target, event.bend, _event_weight(event, time))
        out = result.pose
        results.append(result)
    return out, tuple(results)


def bone_attachment(rig, pose, bone, offset=(0.0, 0.0)):
    """Resolve a local attachment point (for a held prop) into world coordinates."""
    if bone not in rig.bones:
        raise ValueError("unknown attachment bone: " + str(bone))
    if len(offset) != 2 or not all(isfinite(v) for v in offset):
        raise ValueError("invalid attachment offset")
    return apply(rig.world(pose)[bone], offset)
