"""Procedural facial acting layers for optional facial bones on a 2D rig.

The existing body rig remains valid: every channel is optional and absent
facial bones are ignored. Values are deterministic functions of scene time.
"""
from math import isfinite, sin, pi
from .core import Transform

# brow lift, brow tilt, mouth width, mouth opening, jaw opening
_EXPRESSIONS = {
    "neutral": (0.0, 0.0, 1.0, 0.0, 0.0),
    "happy": (0.16, -0.10, 1.18, 0.12, 0.04),
    "sad": (-0.20, 0.16, 0.82, 0.08, 0.05),
    "angry": (-0.18, -0.22, 0.94, 0.10, 0.08),
    "surprised": (0.30, 0.0, 1.05, 0.72, 0.42),
    "fear": (0.26, 0.18, 0.88, 0.48, 0.30),
    "disgust": (-0.12, 0.24, 0.90, 0.16, 0.10),
    "talk": (0.02, 0.0, 1.0, 0.30, 0.20),
    "smirk": (0.08, -0.16, 1.12, 0.04, 0.02),
}


def _finite_pair(value, label):
    if len(value) != 2 or not all(isfinite(v) for v in value):
        raise ValueError("invalid " + label)
    return tuple(value)


def blink_amount(t, blink_times=(), duration=0.12):
    """Return a smooth 0..1 eyelid closure for timed blink starts."""
    if not isfinite(t) or t < 0 or not isfinite(duration) or duration <= 0:
        raise ValueError("invalid blink timing")
    amount = 0.0
    for start in blink_times:
        if not isfinite(start) or start < 0:
            raise ValueError("invalid blink start")
        u = (t - start) / duration
        if 0.0 <= u <= 1.0:
            # A symmetric close/open pulse with zero velocity at both ends.
            pulse = sin(pi * u) ** 2
            amount = max(amount, pulse)
    return amount


def facial_pose(base, t, expression="neutral", intensity=1.0,
                gaze=(0.0, 0.0), blink_times=(), blink_duration=0.12,
                idle_breath=0.0):
    """Layer expression, gaze and blinks over a base pose.

    Optional bone names: left_eye, right_eye, left_brow, right_brow,
    mouth and jaw. Eye gaze is normalized/clamped to +/-0.25 rig units.
    """
    if not isfinite(t) or t < 0 or not isfinite(intensity) or not 0 <= intensity <= 1:
        raise ValueError("invalid facial parameters")
    if not isfinite(idle_breath) or not 0 <= idle_breath <= 1:
        raise ValueError("invalid idle breath")
    gx, gy = _finite_pair(gaze, "gaze")
    gx, gy = max(-0.25, min(0.25, gx)), max(-0.25, min(0.25, gy))
    if expression not in _EXPRESSIONS:
        raise ValueError("unknown expression: " + str(expression))
    brow, tilt, width, opening, jaw_open = _EXPRESSIONS[expression]
    blink = blink_amount(t, blink_times, blink_duration)
    out = dict(base)

    def layer(name, dx=0.0, dy=0.0, rotation=0.0, sx=1.0, sy=1.0):
        if name not in out:
            return
        p = out[name]
        out[name] = Transform(p.x + dx, p.y + dy, p.rotation + rotation,
                              p.sx * sx, p.sy * sy)

    for side, sign in (("left", -1.0), ("right", 1.0)):
        layer(side + "_eye", dx=gx, dy=gy,
              sy=max(0.06, 1.0 - 0.94 * blink))
        layer(side + "_brow", dy=brow * intensity,
              rotation=tilt * intensity * sign)
    layer("mouth", sx=1.0 + (width - 1.0) * intensity,
          sy=max(0.05, 1.0 + (opening - 1.0) * intensity))
    layer("jaw", rotation=jaw_open * intensity)
    # Tiny idle facial motion avoids a frozen mask without changing expression.
    if idle_breath:
        micro = sin(2 * pi * 0.22 * t) * 0.008 * idle_breath
        layer("mouth", dy=micro)
    return out
