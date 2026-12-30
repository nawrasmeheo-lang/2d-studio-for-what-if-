"""Automatic scene planning, independent of the drawing backend."""
import math

def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))

def smooth(x):
    x = clamp(x)
    return x*x*(3-2*x)

def camera_frame(time, duration, mood="calm"):
    """Normalized camera zoom, shake and lighting intensity."""
    t = max(0.0, time)
    d = max(0.001, duration)
    p = clamp(t/d)
    zoom = 1.0 + 0.08*smooth(p)
    shake = 0.0
    light = 1.0
    if mood == "tense":
        zoom += 0.12*smooth(p)
        light = 0.75
    elif mood == "impact":
        zoom += 0.18*smooth(p)
        shake = (1-p)*math.sin(t*45)*0.025
        light = 0.85 + 0.15*abs(math.sin(t*12))
    elif mood == "dark":
        light = 0.55
    return {"zoom": zoom, "offset_x": shake, "offset_y": -shake*0.5,
            "light": light}

def plan_scene(background, duration, actors, mood="calm"):
    """Build a declarative scene. Actors need action and optional start/end positions."""
    if duration <= 0:
        raise ValueError("duration must be positive")
    result = []
    for actor in actors:
        start = tuple(actor.get("start", (0.5, 0.8)))
        end = tuple(actor.get("end", start))
        item = dict(actor)
        item.update(name=actor["name"], action=actor.get("action", "idle"),
                    expression=actor.get("expression", "neutral"),
                    start=start, end=end, speech=actor.get("speech", []))
        result.append(item)
    return {"background": background, "duration": duration,
            "mood": mood, "actors": result}

def actor_position(actor, time, duration):
    p = smooth(time / max(duration, 0.001))
    return tuple(a+(b-a)*p for a,b in zip(actor["start"], actor["end"]))

def speech_level(actor, time):
    for start, end, level in actor.get("speech", []):
        if start <= time <= end:
            return clamp(level)
    return 0.0
