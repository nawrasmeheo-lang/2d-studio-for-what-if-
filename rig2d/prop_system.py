"""Deterministic, time-sampled prop interactions for scene playback."""
from dataclasses import dataclass, replace
from math import isfinite

from .environment import EnvironmentProp


_ACTIONS = {
    "move", "rotate", "scale", "set_state", "show", "hide",
    "attach", "detach", "pickup", "drop", "use", "open", "close",
    "activate", "deactivate", "break", "repair",
}


def _number(value, label, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("invalid " + label)
    if positive and value <= 0:
        raise ValueError("invalid " + label)
    return float(value)


@dataclass(frozen=True)
class PropEvent:
    start: float
    end: float
    prop_id: str
    action: str
    position: tuple | None = None
    rotation: float | None = None
    scale: float | None = None
    state: str | None = None
    visible: bool | None = None
    attachment: str | None = None

    def __post_init__(self):
        start = _number(self.start, "event start")
        end = _number(self.end, "event end")
        if start < 0 or end < start:
            raise ValueError("invalid prop event timing")
        if not isinstance(self.prop_id, str) or not self.prop_id.strip():
            raise ValueError("prop_id required")
        if self.action not in _ACTIONS:
            raise ValueError("unsupported prop action: " + str(self.action))
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)
        if self.position is not None:
            if not isinstance(self.position, (tuple, list)) or len(self.position) != 2:
                raise ValueError("position must be a 2D point")
            object.__setattr__(self, "position", tuple(_number(v, "position") for v in self.position))
        if self.rotation is not None:
            object.__setattr__(self, "rotation", _number(self.rotation, "rotation"))
        if self.scale is not None:
            object.__setattr__(self, "scale", _number(self.scale, "scale", positive=True))
        if self.state is not None and (not isinstance(self.state, str) or not self.state.strip()):
            raise ValueError("invalid prop state")
        if self.visible is not None and type(self.visible) is not bool:
            raise ValueError("visible must be boolean")
        if self.attachment is not None and (not isinstance(self.attachment, str) or not self.attachment.strip()):
            raise ValueError("invalid attachment target")
        required = {
            "move": self.position is not None,
            "rotate": self.rotation is not None,
            "scale": self.scale is not None,
            "set_state": self.state is not None,
            "attach": self.attachment is not None,
            "pickup": self.attachment is not None,
        }
        if self.action in required and not required[self.action]:
            raise ValueError(self.action + " event is missing its target value")
        if self.action == "drop" and self.position is None:
            raise ValueError("drop event requires a world position")


@dataclass(frozen=True)
class PropPose:
    prop_id: str
    asset: str
    position: tuple
    rotation: float
    scale: float
    opacity: float
    visible: bool
    state: str | None
    attachment: str | None = None

    def __post_init__(self):
        if not isinstance(self.prop_id, str) or not self.prop_id or not isinstance(self.asset, str) or not self.asset:
            raise ValueError("prop pose identity and asset are required")
        if not isinstance(self.position, (tuple, list)) or len(self.position) != 2:
            raise ValueError("invalid prop pose position")
        object.__setattr__(self, "position", tuple(_number(v, "prop pose position") for v in self.position))
        _number(self.rotation, "prop pose rotation")
        _number(self.scale, "prop pose scale", positive=True)
        opacity = _number(self.opacity, "prop pose opacity")
        if not 0 <= opacity <= 1:
            raise ValueError("invalid prop pose opacity")
        if type(self.visible) is not bool:
            raise ValueError("prop pose visibility must be boolean")
        if self.state is not None and not isinstance(self.state, str):
            raise ValueError("invalid prop pose state")
        if self.attachment is not None and not isinstance(self.attachment, str):
            raise ValueError("invalid prop pose attachment")


def _lerp(start, end, amount):
    return tuple(a + (b - a) * amount for a, b in zip(start, end))


def _sample_transform(initial, events, time, actions, attribute):
    candidates = [(index, event) for index, event in enumerate(events)
                  if event.action in actions and event.start <= time]
    if not candidates:
        return initial
    index, selected = max(candidates, key=lambda pair: (pair[1].start, pair[0]))
    baseline = initial
    earlier = [(i, event) for i, event in candidates
               if i != index and event.end <= selected.start]
    if earlier:
        _, previous = max(earlier, key=lambda pair: (pair[1].start, pair[0]))
        baseline = getattr(previous, attribute)
    target = getattr(selected, attribute)
    amount = 1.0 if selected.end == selected.start else min(
        1.0, max(0.0, (time - selected.start) / (selected.end - selected.start))
    )
    if isinstance(target, tuple):
        return _lerp(baseline, target, amount)
    return baseline + (target - baseline) * amount


def sample_prop_poses(props, events, time):
    """Sample all props at an absolute scene time without mutating input objects."""
    if isinstance(time, bool) or not isinstance(time, (int, float)) or not isfinite(time) or time < 0:
        raise ValueError("invalid prop sample time")
    props = tuple(props)
    events = tuple(events)
    if not all(isinstance(prop, EnvironmentProp) for prop in props):
        raise TypeError("props must contain EnvironmentProp objects")
    if not all(isinstance(event, PropEvent) for event in events):
        raise TypeError("events must contain PropEvent objects")
    by_id = {prop.id: prop for prop in props}
    if len(by_id) != len(props):
        raise ValueError("duplicate prop ids")
    for event in events:
        if event.prop_id not in by_id:
            raise ValueError("event references unknown prop: " + event.prop_id)

    result = []
    for prop in props:
        own = [(index, event) for index, event in enumerate(events)
               if event.prop_id == prop.id]
        own_events = [event for _, event in own]
        for event in own_events:
            requested_state = event.state if event.action == "set_state" else {
                "open": "open", "close": "closed", "activate": "active",
                "deactivate": "inactive", "break": "broken", "repair": "default",
            }.get(event.action)
            if requested_state is not None and prop.states and requested_state not in prop.states:
                raise ValueError("prop " + prop.id + " has no visual state: " + requested_state)
        position_events = [event for event in own_events if event.action in ("move", "drop")]
        rotation_events = [event for event in own_events if event.action == "rotate"]
        scale_events = [event for event in own_events if event.action == "scale"]
        position = _sample_transform(prop.position, position_events, time, {"move", "drop"}, "position")
        rotation = _sample_transform(prop.rotation, rotation_events, time, {"rotate"}, "rotation")
        scale = _sample_transform(1.0, scale_events, time, {"scale"}, "scale")

        discrete = [(index, event) for index, event in own if event.start <= time]
        discrete.sort(key=lambda pair: (pair[1].start, pair[0]))
        visible = True
        state = "default" if prop.states else None
        attachment = None
        for _, event in discrete:
            if event.action == "hide":
                visible = False
            elif event.action == "show":
                visible = True
            elif event.action == "set_state":
                state = event.state
            elif event.action == "open":
                state = "open"
            elif event.action == "close":
                state = "closed"
            elif event.action == "activate":
                state = "active"
            elif event.action == "deactivate":
                state = "inactive"
            elif event.action == "break":
                state = "broken"
            elif event.action == "repair":
                state = "default"
            elif event.action in ("attach", "pickup"):
                attachment = event.attachment
            elif event.action in ("detach", "drop"):
                attachment = None
        asset = prop.states.get(state, prop.asset) if state is not None else prop.asset
        result.append(PropPose(prop.id, asset, position, rotation, scale,
                               prop.opacity, visible, state, attachment))
    return tuple(result)



def resolve_prop_attachments(poses, attachment_points):
    """Move attached props to their actor's resolved world-space hand/socket point."""
    if not isinstance(attachment_points, dict):
        raise TypeError("attachment_points must be a mapping")
    for name, point in attachment_points.items():
        if (not isinstance(name, str) or not name
                or not isinstance(point, (tuple, list)) or len(point) != 2
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not isfinite(v)
                       for v in point)):
            raise ValueError("resolved attachment must be a finite 2D point")
    resolved = []
    for pose in poses:
        if pose.attachment is None:
            resolved.append(pose)
            continue
        point = attachment_points.get(pose.attachment)
        if point is None:
            resolved.append(pose)
            continue
        if not isinstance(point, (tuple, list)) or len(point) != 2:
            raise ValueError("resolved attachment must be a 2D point")
        resolved.append(replace(pose, position=tuple(_number(v, "attachment position") for v in point)))
    return tuple(resolved)
