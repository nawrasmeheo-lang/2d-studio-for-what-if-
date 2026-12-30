"""Explicit built-in addon registration; no automatic native activation."""
from .addons import Manifest
from .addon_runtime import Runtime
from .mesh_acceleration_addon import MeshAccelerationAddon
from .skeleton_addon import SkeletonAddon
from .physics_addon import PhysicsAddon
from .skin_addon import SkinAddon
from .animation_addon import AnimationAddon

def create_runtime(*, native_mesh=False):
    runtime = Runtime()
    runtime.register(
        Manifest("mesh_acceleration", "0.1.0", provides=("mesh.affine",)),
        lambda: MeshAccelerationAddon(prefer_native=native_mesh),
    )
    runtime.register(Manifest("skeleton", "0.1.0", provides=("skeleton.world_pose",)), SkeletonAddon)
    runtime.register(Manifest("physics", "0.1.0", provides=("physics.spring","physics.chain","physics.foot_lock","physics.balance")), PhysicsAddon)
    runtime.register(Manifest("skin", "0.1.0", requires=("skeleton","mesh_acceleration"), provides=("skin.deform",)), SkinAddon)
    runtime.register(Manifest("animation", "0.1.0", provides=("animation.sample",)), AnimationAddon)
    return runtime
