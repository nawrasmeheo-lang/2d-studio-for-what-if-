"""Deterministic camera blocking from story beats and actor staging."""
from math import isfinite


_FRAMING = {
    "establishing": 0.78, "wide": 0.88, "medium": 1.0,
    "close": 1.24, "close-up": 1.28, "extreme-close": 1.55,
    "action": 1.08, "over-shoulder": 1.12,
}


def _clamp(value, low, high):
    return max(low, min(high, value))


def _point(value, size):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("actor staging points must be 2D")
    x, y = value
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool)
               and isfinite(v) for v in (x, y)):
        raise ValueError("actor staging points must be finite")
    return (float(x) * size[0], float(y) * size[1])


def plan_camera_keys(shot, environment_size):
    """Return ordered v1 camera key dictionaries for one planned story shot.

    The camera favors the speaking actor for close framings, keeps groups readable
    for wide framings, and adds restrained push/pan movement from shot direction.
    """
    if (not isinstance(environment_size, (tuple, list)) or len(environment_size) != 2
            or any(type(v) is not int or v <= 0 for v in environment_size)):
        raise ValueError("invalid environment size")
    duration = float(shot.get("duration", 0))
    if not isfinite(duration) or duration <= 0:
        raise ValueError("shot duration must be positive")
    actors = shot.get("actors", [])
    if not isinstance(actors, list) or not actors:
        raise ValueError("cinematic camera requires at least one staged actor")
    width, height = environment_size
    starts, ends = [], []
    for actor in actors:
        starts.append(_point(actor.get("start", (0.5, 0.8)), environment_size))
        ends.append(_point(actor.get("end", actor.get("start", (0.5, 0.8))),
                           environment_size))
    framing = str(shot.get("shot_type", "wide")).strip().lower().replace("_", "-")
    zoom = _FRAMING.get(framing, 1.0)
    mood = str(shot.get("mood", "calm")).lower()
    intensity = _clamp(float(shot.get("action_intensity", 0.0)), 0.0, 1.0)
    if mood in ("tense", "impact", "fear", "surprise"):
        intensity = max(intensity, 0.55)
    direction = str(shot.get("camera_direction", "")).lower()
    speakers = {str(line.get("character", "")).casefold()
                for line in shot.get("dialogue", []) if isinstance(line, dict)}
    primary_index = next((i for i, actor in enumerate(actors)
                          if actor.get("dialogue") or actor.get("speech")
                          or str(actor.get("name", "")).casefold() in speakers), 0)
    if framing in ("close", "close-up", "extreme-close", "over-shoulder"):
        start_center, end_center = starts[primary_index], ends[primary_index]
    else:
        start_center = (sum(p[0] for p in starts)/len(starts),
                        sum(p[1] for p in starts)/len(starts))
        end_center = (sum(p[0] for p in ends)/len(ends),
                      sum(p[1] for p in ends)/len(ends))
    pan_x = width * (0.07 if "right" in direction else -0.07 if "left" in direction else 0.0)
    pan_y = height * (0.05 if "down" in direction else -0.05 if "up" in direction else 0.0)
    start_zoom = zoom * (1.0 - 0.035 * intensity)
    end_zoom = zoom * (1.0 + 0.11 * intensity)
    if "pull" in direction or "out" in direction:
        end_zoom = max(0.62, zoom * 0.9)
    if "static" in direction:
        end_zoom = start_zoom
        end_center = start_center
    start_center = (_clamp(start_center[0], 0, width),
                    _clamp(start_center[1], 0, height))
    end_center = (_clamp(end_center[0] + pan_x, 0, width),
                  _clamp(end_center[1] + pan_y, 0, height))
    middle_time = duration * 0.55
    middle_center = tuple(a + (b-a)*0.62 for a, b in zip(start_center, end_center))
    middle_zoom = start_zoom + (end_zoom-start_zoom)*0.68
    return [
        {"time": 0.0, "center": [round(v, 3) for v in start_center],
         "zoom": round(start_zoom, 4)},
        {"time": round(middle_time, 4),
         "center": [round(v, 3) for v in middle_center],
         "zoom": round(middle_zoom, 4)},
        {"time": duration, "center": [round(v, 3) for v in end_center],
         "zoom": round(end_zoom, 4)},
    ]
