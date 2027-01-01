"""Time-aligned viseme blending for deterministic 2D lip-sync.

This module consumes timed viseme labels produced by a transcript/phoneme
aligner. It does not claim to infer phonemes from spelling; alignment remains
the responsibility of the upstream speech pipeline.
"""
from dataclasses import dataclass
from math import isfinite
from .core import Transform

# width, opening, roundness, jaw rotation
_SHAPES = {
    "sil": (1.0, 0.02, 0.0, 0.0),
    "AI": (1.12, 0.52, 0.0, 0.22),
    "E": (1.18, 0.28, 0.0, 0.12),
    "O": (0.78, 0.48, 1.0, 0.20),
    "U": (0.72, 0.22, 1.0, 0.10),
    "FV": (0.90, 0.12, 0.0, 0.04),
    "MBP": (0.82, 0.02, 0.0, 0.0),
    "L": (1.02, 0.18, 0.0, 0.08),
    "WQ": (0.70, 0.16, 1.0, 0.06),
    "TH": (1.05, 0.22, 0.0, 0.10),
}


@dataclass(frozen=True)
class VisemeCue:
    start: float
    end: float
    viseme: str
    strength: float = 1.0

    def __post_init__(self):
        if (not all(isfinite(v) for v in (self.start, self.end, self.strength))
                or self.start < 0 or self.end <= self.start
                or not 0 <= self.strength <= 1):
            raise ValueError("invalid viseme cue")
        if self.viseme not in _SHAPES:
            raise ValueError("unknown viseme: " + str(self.viseme))


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def viseme_weights(t, cues, transition=0.045):
    """Return normalized coarticulation weights for all active visemes."""
    if not isfinite(t) or t < 0 or not isfinite(transition) or transition < 0:
        raise ValueError("invalid lip-sync time or transition")
    raw = {}
    for cue in cues:
        if not isinstance(cue, VisemeCue):
            raise TypeError("cues must contain VisemeCue values")
        if cue.start <= t < cue.end:
            attack = 1.0 if transition == 0 else _smooth((t-cue.start)/transition)
            release = 1.0 if transition == 0 else _smooth((cue.end-t)/transition)
            raw[cue.viseme] = raw.get(cue.viseme, 0.0) + cue.strength*attack*release
    total = sum(raw.values())
    if total <= 1e-12:
        return {"sil": 1.0}
    return {name: value/total for name, value in raw.items()}


def lip_sync_pose(base, t, cues, transition=0.045, intensity=1.0):
    """Apply blended visemes to optional mouth/jaw bones in a copied pose."""
    if not isfinite(intensity) or not 0 <= intensity <= 1:
        raise ValueError("intensity must be between zero and one")
    weights = viseme_weights(t, cues, transition)
    target = [sum(_SHAPES[name][i]*weight for name, weight in weights.items())
              for i in range(4)]
    width, opening, roundness, jaw = target
    out = dict(base)
    if "mouth" in out:
        p = out["mouth"]
        out["mouth"] = Transform(
            p.x, p.y, p.rotation,
            p.sx * (1.0 + (width-1.0)*intensity),
            p.sy * (1.0 + (opening-1.0)*intensity))
    if "jaw" in out:
        p = out["jaw"]
        out["jaw"] = Transform(p.x, p.y,
                               p.rotation + jaw*intensity,
                               p.sx, p.sy)
    if "mouth_round" in out:
        p = out["mouth_round"]
        out["mouth_round"] = Transform(p.x, p.y, p.rotation,
                                       p.sx*(1.0+(roundness-1.0)*intensity),
                                       p.sy)
    return out
