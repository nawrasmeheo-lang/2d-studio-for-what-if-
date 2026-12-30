"""Optional affine mesh service; Python fallback by default."""
from .native_backend import NativeBackend, python_deform_points

class MeshAccelerationAddon:
    def __init__(self, prefer_native=False):
        self.prefer_native = prefer_native
        self.backend = None
        self.mode = "python"

    def start(self, context):
        if self.prefer_native:
            try:
                self.backend = NativeBackend().load()
                self.mode = "rust"
            except ModuleNotFoundError as exc:
                if exc.name != "ash_native":
                    raise
        context.services["publish"]("mesh.affine", self.deform)

    def deform(self, points, matrix):
        if self.backend is not None:
            return self.backend.deform_points(points, matrix)
        if len(matrix) != 6:
            raise ValueError("expected six affine coefficients")
        points = list(points)
        if any(len(p) != 2 for p in points):
            raise ValueError("expected 2D points")
        return python_deform_points(points, matrix)

    def stop(self):
        self.backend = None
        self.mode = "python"

def create_addon():
    return MeshAccelerationAddon()
