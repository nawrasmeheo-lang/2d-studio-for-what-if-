"""Reusable deterministic easing curves for character and camera animation."""
from math import isfinite, pi


_EASING = {
    "linear": lambda t: t,
    "smoothstep": lambda t: t * t * (3.0 - 2.0 * t),
    "smootherstep": lambda t: t * t * t * (t * (t * 6.0 - 15.0) + 10.0),
    "ease_in": lambda t: t * t,
    "ease_out": lambda t: 1.0 - (1.0 - t) * (1.0 - t),
    "ease_in_cubic": lambda t: t ** 3,
    "ease_out_cubic": lambda t: 1.0 - (1.0 - t) ** 3,
    "ease_in_out_cubic": lambda t: 4.0 * t ** 3 if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0,
    "sine": lambda t: 0.5 - 0.5 * __import__("math").cos(pi * t),
    "ease_in_out": lambda t: 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0,
}


def apply_easing(progress, curve="smoothstep"):
    """Map normalized progress to a bounded easing curve.

    All curves preserve exact endpoints and are deterministic. Invalid curve names
    and non-finite progress values fail loudly rather than producing corrupt poses.
    """
    if not isfinite(progress):
        raise ValueError("progress must be finite")
    try:
        easing = _EASING[curve]
    except (KeyError, TypeError):
        raise ValueError("unknown easing curve: " + str(curve)) from None
    return easing(max(0.0, min(1.0, float(progress))))
