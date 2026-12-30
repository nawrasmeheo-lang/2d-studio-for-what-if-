"""Automatic 2D character motion. Coordinates are normalized to a 100-unit body."""
import math

TAU = 2 * math.pi
POSES = {
    "idle": (0, 0, 0, 0),
    "walk": (-0.65, 0.65, 0.55, -0.55),
    "run": (-1.0, 1.0, 0.9, -0.9),
    "jump": (-1.5, 1.5, -0.7, 0.7),
    "attack": (-2.0, 0.5, 0.3, -0.3),
    "hurt": (1.2, -0.8, -0.5, 0.5),
    "sit": (0.2, -0.2, -1.3, -1.3),
}
EXPRESSIONS = {"neutral", "angry", "happy", "sad", "scared", "surprised"}

def character_frame(action, time, expression="neutral", speech=0.0):
    """Return root displacement, joint angles, facial expression and mouth opening."""
    if action not in POSES:
        raise ValueError("Unknown action: " + str(action))
    if expression not in EXPRESSIONS:
        raise ValueError("Unknown expression: " + str(expression))
    t = max(0.0, float(time))
    phase = t * TAU * (2.5 if action == "run" else 1.6)
    cycle = math.sin(phase)
    amplitude = 0.0 if action in ("idle", "sit") else 1.0
    angles = tuple(a * cycle * amplitude for a in POSES[action])
    if action == "idle":
        angles = (0.05*cycle, -0.05*cycle, 0, 0)
    if action == "sit":
        angles = POSES[action]
    bob = abs(cycle) * (4 if action == "run" else 2) if action in ("walk", "run") else 0
    if action == "jump":
        bob = 24 * abs(math.sin(t * math.pi))
    return {"angles": angles, "root_y": -bob, "expression": expression,
            "mouth": max(0.0, min(1.0, float(speech)))}

def interpolate(a, b, u):
    u = max(0.0, min(1.0, float(u)))
    u = u*u*(3-2*u)
    return a + (b-a)*u
