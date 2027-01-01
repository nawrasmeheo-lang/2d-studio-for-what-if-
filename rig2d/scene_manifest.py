"""Portable scene JSON loader; asset references remain relative to the environment root."""
import json
from pathlib import Path

from .environment_manifest import load_environment
from .scene_schema import Actor, CameraKey, Scene
from .motion_controller import MotionEvent
from .face_animation import ExpressionEvent
from .secondary_rig import ChainBinding
from .prop_system import PropEvent
from .actor_ik import IKTargetEvent


def safe_path(root, value):
    root = Path(root).resolve()
    if not isinstance(value, str) or not value:
        raise ValueError("asset path required")
    target = (root / value).resolve()
    if not target.is_relative_to(root):
        raise ValueError("asset escapes scene root")
    return target


def load_scene(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError("unsupported scene version")
    env_path = safe_path(path.parent, data["environment"])
    env = load_environment(env_path)
    actors = []
    for item in data.get("actors", []):
        target = safe_path(env_path.parent, item["asset"])
        motion = tuple(MotionEvent(**event) for event in item.get("motion", []))
        face_events = tuple(ExpressionEvent(**event) for event in item.get("face_events", []))
        chain_bindings = tuple(ChainBinding(
            root=binding["root"], bones=tuple(binding["bones"]),
            lengths=tuple(binding["lengths"]),
            direction=tuple(binding.get("direction", (0., 1.))),
            frequency=binding.get("frequency", 10.), damping=binding.get("damping", .85),
        ) for binding in item.get("chain_bindings", []))
        ik_events = tuple(IKTargetEvent(**event) for event in item.get("ik_events", []))
        attachment_points = {}
        for name, spec in item.get("attachment_points", {}).items():
            if not isinstance(spec, dict):
                raise ValueError("actor attachment point must be an object")
            attachment_points[name] = (spec["bone"], tuple(spec.get("offset", (0., 0.))))
        actors.append(Actor(
            item["id"], str(target.relative_to(env_path.parent)), item["anchor"],
            item.get("scale", 1.), item.get("z", 1.), motion, face_events, chain_bindings,
            tuple(item["position"]) if item.get("position") is not None else None,
            tuple(item.get("phonemes", [])), ik_events, attachment_points,
            item.get("character_name"),
        ))
    keys = tuple(CameraKey(k["time"], tuple(k["center"]), k.get("zoom", 1.))
                 for k in data.get("camera", []))
    metadata = data.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be object")
    prop_events = tuple(PropEvent(**event) for event in data.get("prop_events", []))
    return Scene(env, data["duration"], tuple(actors), keys, metadata, prop_events)
