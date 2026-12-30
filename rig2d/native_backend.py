"""Optional Rust acceleration contract. Pure Python remains the default."""
import importlib
from .addons import AddonError

API_VERSION = 1

class NativeBackend:
    def __init__(self, module_name="ash_native"):
        self.module_name = module_name
        self.module = None

    def load(self):
        module = importlib.import_module(self.module_name)
        if getattr(module, "API_VERSION", None) != API_VERSION:
            raise AddonError("incompatible native backend API")
        deform = getattr(module, "deform_points", None)
        if not callable(deform):
            raise AddonError("native backend lacks deform_points")
        self.module = module
        return self

    def deform_points(self, points, matrix):
        if self.module is None:
            raise AddonError("native backend not loaded")
        if len(matrix) != 6:
            raise ValueError("expected six affine coefficients")
        source = [tuple(p) for p in points]
        if any(len(p) != 2 for p in source):
            raise ValueError("expected 2D points")
        result = self.module.deform_points(source, tuple(matrix))
        if len(result) != len(source) or any(len(p) != 2 for p in result):
            raise AddonError("invalid native output")
        return [tuple(p) for p in result]

def python_deform_points(points, matrix):
    a,b,c,d,tx,ty = matrix
    return [(a*x+c*y+tx, b*x+d*y+ty) for x,y in points]
