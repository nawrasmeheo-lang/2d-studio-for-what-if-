"""Explicit built-in addon registration; no automatic native activation."""
from .addons import Manifest
from .addon_runtime import Runtime
from .mesh_acceleration_addon import MeshAccelerationAddon

def create_runtime(*, native_mesh=False):
    runtime = Runtime()
    runtime.register(
        Manifest("mesh_acceleration", "0.1.0", provides=("mesh.affine",)),
        lambda: MeshAccelerationAddon(prefer_native=native_mesh),
    )
    return runtime
