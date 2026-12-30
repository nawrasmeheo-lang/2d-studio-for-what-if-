"""Native mesh actors for automatic scene playback."""
from .character import load_character
from .playback import PerformancePlayer
from .motion_controller import MotionEvent

def build_players(scene, registry):
    players = {}
    for actor in scene["actors"]:
        key = actor.get("rig")
        if key not in registry:
            continue
        if key in players:
            raise ValueError("duplicate mesh actor rig; use distinct instance keys")
        spec = registry[key]
        character = load_character(spec["manifest"])
        duration = scene["duration"]
        events = actor.get("motion_events")
        if events is None:
            action = actor.get("action", "idle")
            action = action if action in ("walk", "run", "jump", "idle") else "idle"
            events = [MotionEvent(0, duration, action)]
        else:
            events = [MotionEvent(**event) for event in events]
        players[key] = PerformancePlayer(character, events=events,
            chain_bindings=spec.get("chains", ()),
            leg_bindings=spec.get("legs", ()))
    return players

def render_mesh_scene(scene, time, registry, size=(640,360), background=None):
    from scene_renderer import render_frame
    players = build_players(scene, registry)
    return render_frame(scene, time, size, background, mesh_players=players)
