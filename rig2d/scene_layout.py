"""Resolve world-space actor placements and camera projection without rendering."""
from dataclasses import dataclass
from math import isfinite
from .scene_schema import Scene
from .camera2d import sample_camera

@dataclass(frozen=True)
class Placement:
    actor_id: str
    asset: str
    world: tuple
    screen: tuple
    scale: float
    z: float

def layout_scene(scene,time,viewport):
    if not isinstance(scene,Scene): raise TypeError("scene required")
    if not isfinite(time) or not 0<=time<=scene.duration: raise ValueError("time outside scene")
    w,h=viewport
    if w<=0 or h<=0: raise ValueError("invalid viewport")
    camera=sample_camera(scene.camera,time,(scene.environment.size[0]/2,scene.environment.size[1]/2))
    placements=[]
    for actor in sorted(scene.actors,key=lambda a:a.z):
        world=scene.environment.anchors[actor.anchor]
        placements.append(Placement(actor.id,actor.asset,world,camera.project(world,viewport),actor.scale*camera.zoom,actor.z))
    return camera,tuple(placements)
