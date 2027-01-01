"""Camera-aware environment compositor, including independently addressable props."""
from math import isfinite

from PIL import Image

from .camera2d import CameraState
from .environment import Environment
from .environment_render import EnvironmentRenderer


def render_camera(renderer, environment, camera, viewport,
                  background=(0, 0, 0, 0), resample=Image.Resampling.BICUBIC,
                  prop_poses=()):
    """Render environment layers and props using world-space camera coordinates."""
    if not isinstance(renderer, EnvironmentRenderer):
        raise TypeError("renderer required")
    if not isinstance(environment, Environment):
        raise TypeError("environment required")
    if not isinstance(camera, CameraState):
        raise TypeError("camera required")
    if (len(viewport) != 2 or any(type(v) != int or v <= 0 for v in viewport)):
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
        ox = layer.offset[0] - (cx - ex) * layer.depth
        oy = layer.offset[1] - (cy - ey) * layer.depth
        matrix = (1 / z, 0, ex - width / (2*z) - ox,
                  0, 1 / z, ey - height / (2*z) - oy)
        if not all(isfinite(v) for v in matrix):
            raise ValueError("camera transform overflow")
        frame = source.transform(viewport, Image.Transform.AFFINE,
                                 matrix, resample=resample)
        if layer.opacity != 1:
            frame.putalpha(frame.getchannel("A").point(lambda a: round(a * layer.opacity)))
        out.alpha_composite(frame)

    props_by_id = {prop.id: prop for prop in environment.props}
    if not prop_poses and environment.props:
        from .prop_system import PropPose
        prop_poses = tuple(PropPose(prop.id, prop.asset, prop.position, prop.rotation, 1.0,
                                   prop.opacity, True, "default" if prop.states else None)
                           for prop in environment.props)
    if prop_poses:
        if not all(getattr(pose, "prop_id", None) in props_by_id for pose in prop_poses):
            raise ValueError("prop pose references unknown environment prop")
        for pose in sorted(prop_poses, key=lambda item: props_by_id[item.prop_id].depth):
            if not pose.visible or pose.opacity <= 0:
                continue
            prop = props_by_id[pose.prop_id]
            source = renderer.image(pose.asset)
            target_size = (max(1, round(prop.size[0] * pose.scale * z)),
                           max(1, round(prop.size[1] * pose.scale * z)))
            sprite = source.resize(target_size, Image.Resampling.LANCZOS)
            if pose.rotation:
                sprite = sprite.rotate(-pose.rotation, resample=Image.Resampling.BICUBIC, expand=True)
            if pose.opacity != 1:
                sprite.putalpha(sprite.getchannel("A").point(
                    lambda alpha: round(alpha * pose.opacity)))
            screen_x = width / 2 + (pose.position[0] - ex - (cx - ex) * prop.depth) * z
            screen_y = height / 2 + (pose.position[1] - ey - (cy - ey) * prop.depth) * z
            if not isfinite(screen_x) or not isfinite(screen_y):
                raise ValueError("prop camera transform overflow")
            left = round(screen_x - sprite.width / 2)
            top = round(screen_y - sprite.height / 2)
            right, bottom = left + sprite.width, top + sprite.height
            clip_left, clip_top = max(0, left), max(0, top)
            clip_right, clip_bottom = min(width, right), min(height, bottom)
            if clip_left >= clip_right or clip_top >= clip_bottom:
                continue
            clipped = sprite.crop((clip_left - left, clip_top - top,
                                   clip_right - left, clip_bottom - top))
            out.alpha_composite(clipped, (clip_left, clip_top))
    return out
