"""Built-in hierarchical skeleton transformation service."""
from .core import Rig

class SkeletonAddon:
    def __init__(self):
        self.active = False

    def start(self, context):
        self.active = True
        context.services["publish"]("skeleton.world_pose", self.world_pose)

    def world_pose(self, rig, pose=None):
        if not self.active:
            raise RuntimeError("skeleton addon stopped")
        if not isinstance(rig, Rig):
            raise TypeError("expected Rig")
        return rig.world(pose or {})

    def stop(self):
        self.active = False
