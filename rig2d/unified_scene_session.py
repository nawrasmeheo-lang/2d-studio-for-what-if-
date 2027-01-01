"""Persistent character and prop playback feeding the unified scene pipeline."""
from dataclasses import dataclass, replace
from math import isfinite

from .actor_surface import ActorPlacement, actor_surface
from .frame_pipeline import FramePipeline, FramePlan
from .prop_system import PropEvent


@dataclass(frozen=True)
class ActorTrack:
    player: object
    placement: object
    actor_id: str | None = None
    aliases: tuple = ()

    def __post_init__(self):
        if not callable(getattr(self.player, "frame", None)):
            raise TypeError("player requires frame()")
        if not callable(self.placement):
            raise TypeError("placement requires callable(time)")
        if self.actor_id is not None and (not isinstance(self.actor_id, str) or not self.actor_id):
            raise ValueError("actor_id must be a non-empty string")
        if not all(isinstance(alias, str) and alias for alias in self.aliases):
            raise ValueError("actor aliases must be non-empty strings")


class UnifiedSceneSession:
    def __init__(self, renderer, environment, actors=(), prop_events=()):
        self.pipeline = FramePipeline(renderer, environment)
        self.actors = tuple(actors)
        if not all(isinstance(actor, ActorTrack) for actor in self.actors):
            raise TypeError("invalid actor track")
        self.prop_events = tuple(prop_events)
        if not all(isinstance(event, PropEvent) for event in self.prop_events):
            raise TypeError("invalid prop event")
        self.last_time = None

    def reset(self):
        for actor in self.actors:
            reset = getattr(actor.player, "reset", None)
            if callable(reset):
                reset()
        self.last_time = None

    def frame(self, time, camera, viewport, plan=None, quality=2, safe=True,
              background=(0, 0, 0, 0)):
        if not isfinite(time) or time < 0:
            raise ValueError("invalid time")
        if self.last_time is not None and time < self.last_time:
            raise ValueError("reset before seeking")
        surfaces = []
        attachments = {}
        try:
            for track in self.actors:
                placement = track.placement(time)
                if not isinstance(placement, ActorPlacement):
                    raise TypeError("invalid placement")
                set_ik_transform = getattr(track.player, "set_ik_world_transform", None)
                if callable(set_ik_transform):
                    set_ik_transform(
                        lambda sample_time, resolver=track.placement: resolver(sample_time)
                    )
                surfaces.append(actor_surface(
                    track.player, time, camera, viewport, placement, quality, safe
                ))
                resolver = getattr(track.player, "attachment_positions", None)
                if callable(resolver):
                    points = resolver()
                    aliases = tuple(dict.fromkeys(
                        alias for alias in (track.actor_id, *track.aliases) if alias
                    ))
                    for alias in aliases:
                        for name, point in points.items():
                            world_point = (
                                placement.position[0] + (point[0] - placement.anchor[0]) * placement.scale,
                                placement.position[1] + (point[1] - placement.anchor[1]) * placement.scale,
                            )
                            attachments[f"{alias}.{name}"] = world_point
            active_plan = FramePlan(prop_events=self.prop_events) if plan is None else plan
            if self.prop_events:
                active_plan = replace(
                    active_plan,
                    prop_events=tuple(active_plan.prop_events) + self.prop_events,
                )
            frame = self.pipeline.render(camera, viewport, time, surfaces, active_plan,
                                         background, attachments=attachments)
        except Exception:
            self.reset()
            raise
        self.last_time = time
        return frame
