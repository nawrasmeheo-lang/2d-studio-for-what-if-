"""High-level manifest -> character session -> MP4 production adapter."""
from .scene_schema import Scene
from .camera2d import CameraState, sample_camera
from .actor_surface import ActorPlacement, actor_source_anchor
from .unified_scene_session import ActorTrack, UnifiedSceneSession
from .video_export import export_session_mp4
from .scene_lighting import LightingPlan
from .frame_pipeline import FramePlan


def build_scene_session(scene, renderer, actor_players, viewport):
    if not isinstance(scene, Scene):
        raise TypeError("Scene required")
    if len(viewport) != 2 or any(type(v) != int or v <= 0 for v in viewport):
        raise ValueError("invalid viewport")
    tracks = []
    for actor in scene.actors:
        if actor.id not in actor_players:
            raise KeyError("missing actor player: " + actor.id)
        player = actor_players[actor.id]
        world = actor.position if actor.position is not None else scene.environment.anchors[actor.anchor]
        anchor = actor_source_anchor(player, viewport)
        placement = ActorPlacement(world, anchor, actor.z, actor.scale)
        aliases = (actor.character_name,) if actor.character_name else ()
        tracks.append(ActorTrack(player, lambda t, p=placement: p, actor.id, aliases))
    session = UnifiedSceneSession(renderer, scene.environment, tracks, scene.prop_events)
    center = (scene.environment.size[0] / 2, scene.environment.size[1] / 2)
    camera_at = lambda t: sample_camera(scene.camera, t, center)
    return session, camera_at


def produce_scene(scene, renderer, actor_players, output, viewport=(640, 360),
                  fps=24, plan=None, dialogue=(), music=None, quality=2, safe=True,
                  effects=(), music_volume=.16, duck_music=True, render_engine=None):
    session, camera_at = build_scene_session(scene, renderer, actor_players, viewport)
    plan_at = (lambda t: plan(t)) if callable(plan) else (lambda t: plan or FramePlan())
    if render_engine is not None:
        return render_engine.export_scene(
            session, output, scene.duration, fps, camera_at, viewport, plan_at,
            dialogue, music, quality, safe, effects, music_volume, duck_music,
        )
    return export_session_mp4(session, output, scene.duration, fps, camera_at,
                              viewport, plan_at, dialogue, music, quality, safe, effects, music_volume, duck_music)
