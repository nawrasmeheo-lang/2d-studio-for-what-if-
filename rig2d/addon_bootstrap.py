"""Explicit built-in addon registration; no automatic native activation."""
from .addons import Manifest
from .addon_runtime import Runtime
from .mesh_acceleration_addon import MeshAccelerationAddon
from .skeleton_addon import SkeletonAddon

def create_runtime(*, native_mesh=False):
    runtime = Runtime()
    runtime.register(
        Manifest("mesh_acceleration", "0.1.0", provides=("mesh.affine",)),
        lambda: MeshAccelerationAddon(prefer_native=native_mesh),
    )
    runtime.register(Manifest("skeleton", "0.1.0", provides=("skeleton.world_pose",)), SkeletonAddon)
    return runtime
