"""Composable frame-level effects for the universal scene renderer."""
from dataclasses import dataclass
from PIL import Image
from .scene_lighting import render_lit_environment, LightingPlan
from .shadows2d import cast_shadows, Occluder
from .atmosphere import render_fog, Atmosphere
from .particles2d import render_particles, ParticleStyle

@dataclass(frozen=True)
class ShadowPass:
    light: tuple
    occluders: tuple
    opacity: int = 180
    def __post_init__(self):
        if len(self.light)!=2: raise ValueError("invalid light")
        if not all(isinstance(x,Occluder) for x in self.occluders): raise ValueError("invalid occluders")
        if type(self.opacity) is not int or not 0<=self.opacity<=255: raise ValueError("invalid opacity")

@dataclass(frozen=True)
class EffectsPlan:
    lighting: LightingPlan = LightingPlan()
    shadows: tuple = ()
    fog: Atmosphere | None = None
    particles: tuple = ()
    def __post_init__(self):
        if not isinstance(self.lighting,LightingPlan): raise TypeError("invalid lighting")
        if not all(isinstance(x,ShadowPass) for x in self.shadows): raise TypeError("invalid shadows")
        if self.fog is not None and not isinstance(self.fog,Atmosphere): raise TypeError("invalid fog")
        if not all(isinstance(x,ParticleStyle) for x in self.particles): raise TypeError("invalid particles")

def render_environment_fx(renderer,environment,camera,viewport,time,plan=None,background=(0,0,0,0)):
    """Background -> lighting -> hard shadows -> fog -> foreground particles."""
    plan=EffectsPlan() if plan is None else plan
    if not isinstance(plan,EffectsPlan): raise TypeError("invalid plan")
    frame=render_lit_environment(renderer,environment,camera,viewport,plan.lighting,background)
    for shadow in plan.shadows:
        frame=cast_shadows(frame,camera,shadow.light,shadow.occluders,shadow.opacity)
    if plan.fog is not None:
        frame=Image.alpha_composite(frame,render_fog(viewport,time,plan.fog))
    for style in plan.particles:
        frame=Image.alpha_composite(frame,render_particles(viewport,time,style))
    return frame
