"""Camera-aware environment compositor. Pillow is the raster backend."""
from math import isfinite
from PIL import Image
from .camera2d import CameraState
from .environment import Environment
from .environment_render import EnvironmentRenderer


def render_camera(renderer, environment, camera, viewport,
                  background=(0, 0, 0, 0), resample=Image.Resampling.BICUBIC):
    """Render a viewport using world-space camera center and layer parallax.

    At zoom=1, a layer at depth=1 follows camera translation fully;
    depth=0 remains screen-relative under translation. Zoom is applied
    around the viewport center. Transparent outside pixels use background.
    """
    if not isinstance(renderer, EnvironmentRenderer):
        raise TypeError("renderer required")
    if not isinstance(environment, Environment):
        raise TypeError("environment required")
    if not isinstance(camera, CameraState):
        raise TypeError("camera required")
    if (len(viewport) != 2 or any(type(v) is not int or v <= 0
                                  for v in viewport)):
        raise ValueError("viewport must contain two positive integers")
    width, height = viewport
    cx, cy = camera.center
    ex, ey = environment.size[0] / 2, environment.size[1] / 2
    z = camera.zoom
    out = Image.new("RGBA", viewport, background)
    for layer in environment.ordered_layers():
        if layer.opacity == 0:
            continue
        source = renderer.image(layer.asset)
        # Camera translation is relative to the environment center.
        ox = layer.offset[0] - (cx - ex) * layer.depth
        oy = layer.offset[1] - (cy - ey) * layer.depth
        # Inverse mapping: screen pixel -> source pixel.
        matrix = (1 / z, 0, ex - width / (2*z) - ox,
                  0, 1 / z, ey - height / (2*z) - oy)
        if not all(isfinite(v) for v in matrix):
            raise ValueError("camera transform overflow")
        frame = source.transform(viewport, Image.Transform.AFFINE,
                                 matrix, resample=resample)
        if layer.opacity != 1:
            frame.putalpha(frame.getchannel("A").point(
                lambda a: round(a * layer.opacity)))
        out.alpha_composite(frame)
    return out
