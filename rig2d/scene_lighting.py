"""Unified environment camera, illumination and grading pipeline."""
from dataclasses import dataclass, field
from .environment_camera_render import render_camera
from .lighting import Grade, apply_grade
from .point_lights import PointLight, illuminate

@dataclass(frozen=True)
class LightingPlan:
    ambient: tuple = (255,255,255)
    lights: tuple = ()
    grade: Grade = field(default_factory=Grade)
    def __post_init__(self):
        if len(self.ambient)!=3 or any(type(v) is not int or not 0<=v<=255 for v in self.ambient):
            raise ValueError("invalid ambient")
        if not all(isinstance(v,PointLight) for v in self.lights):
            raise ValueError("invalid lights")
        if not isinstance(self.grade,Grade): raise TypeError("invalid grade")

def render_lit_environment(renderer, environment, camera, viewport,
                           plan=None, background=(0,0,0,0)):
    plan=LightingPlan() if plan is None else plan
    if not isinstance(plan,LightingPlan): raise TypeError("invalid plan")
    frame=render_camera(renderer,environment,camera,viewport,background)
    if plan.lights or plan.ambient!=(255,255,255):
        frame=illuminate(frame,camera,plan.lights,plan.ambient)
    return apply_grade(frame,plan.grade)
