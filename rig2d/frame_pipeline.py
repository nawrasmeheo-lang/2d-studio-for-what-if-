"""Unified, reusable 2D frame pipeline. All surfaces are viewport-sized RGBA."""
from dataclasses import dataclass
from math import isfinite

from .environment_camera_render import render_camera
from .depth_compositor import Surface, composite_depth
from .scene_layers_fx import shadow_surface, SoftShadowSurface
from .scene_lighting import LightingPlan
from .lighting import apply_grade
from .point_lights import illuminate
from .atmosphere import Atmosphere, render_fog
from .particles2d import ParticleStyle, render_particles
from .prop_system import PropEvent, sample_prop_poses, resolve_prop_attachments


@dataclass(frozen=True)
class EffectLayer:
    depth: float
    effect: object
    opacity: float = 1.

    def __post_init__(self):
        if not isfinite(self.depth):
            raise ValueError("invalid depth")
        if not isfinite(self.opacity) or not 0 <= self.opacity <= 1:
            raise ValueError("invalid opacity")
        if not isinstance(self.effect, (Atmosphere, ParticleStyle)):
            raise TypeError("invalid effect")


@dataclass(frozen=True)
class FramePlan:
    environment_depth: float = 0.
    lighting: LightingPlan = LightingPlan()
    shadows: tuple = ()
    effects: tuple = ()
    prop_events: tuple = ()

    def __post_init__(self):
        if not isfinite(self.environment_depth):
            raise ValueError("invalid depth")
        if not isinstance(self.lighting, LightingPlan):
            raise TypeError("invalid lighting")
        if not all(isinstance(s, SoftShadowSurface) for s in self.shadows):
            raise TypeError("invalid shadows")
        if not all(isinstance(e, EffectLayer) for e in self.effects):
            raise TypeError("invalid effects")
        if not all(isinstance(e, PropEvent) for e in self.prop_events):
            raise TypeError("invalid prop events")


class FramePipeline:
    def __init__(self, renderer, environment):
        self.renderer = renderer
        self.environment = environment

    def render(self, camera, viewport, time, actors=(), plan=None, background=(0, 0, 0, 0),
               attachments=None):
        if not isfinite(time):
            raise ValueError("invalid time")
        plan = FramePlan() if plan is None else plan
        if not isinstance(plan, FramePlan):
            raise TypeError("invalid plan")
        prop_poses = sample_prop_poses(self.environment.props, plan.prop_events, time)
        prop_poses = resolve_prop_attachments(prop_poses, attachments or {})
        layers = [Surface(render_camera(self.renderer, self.environment, camera,
                                        viewport, prop_poses=prop_poses),
                          plan.environment_depth)]
        for actor in actors:
            if not isinstance(actor, Surface):
                raise TypeError("actors must be Surface objects")
            layers.append(actor)
        for shadow in plan.shadows:
            layers.append(shadow_surface(viewport, camera, shadow))
        for item in plan.effects:
            if item.opacity == 0:
                continue
            image = render_fog(viewport, time, item.effect) if isinstance(item.effect, Atmosphere) else render_particles(viewport, time, item.effect)
            layers.append(Surface(image, item.depth, item.opacity))
        frame = composite_depth(viewport, layers, background)
        lighting = plan.lighting
        if lighting.lights or lighting.ambient != (255, 255, 255):
            frame = illuminate(frame, camera, lighting.lights, lighting.ambient)
        return apply_grade(frame, lighting.grade)
