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
    """Compatibility wrapper for one-shot rendering; use MeshSceneSession for sequences."""
    return MeshSceneSession(scene, registry).frame(time, size, background)


class MeshSceneSession:
    """Reuse stateful mesh players across sequential scene frames."""
    def __init__(self, scene, registry):
        self.scene = scene
        self.players = build_players(scene, registry)
        self.last_time = None

    def frame(self, time, size=(640,360), background=None):
        if self.last_time is not None and time < self.last_time:
            raise ValueError("scene time must be monotonic; call reset before seeking")
        from scene_renderer import render_frame
        image = render_frame(self.scene, time, size, background,
                             mesh_players=self.players)
        self.last_time = time
        return image

    def reset(self):
        for player in self.players.values():
            player.reset()
        self.last_time = None
