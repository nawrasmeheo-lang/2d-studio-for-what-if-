"""Deterministic facial-expression cues for rendered 2D characters."""
from dataclasses import dataclass
from math import isfinite

from .character_generation import EXPRESSIONS


@dataclass(frozen=True)
class ExpressionEvent:
    start: float
    end: float
    expression: str
    priority: int = 0

    def __post_init__(self):
        if not isfinite(self.start) or not isfinite(self.end) or self.start < 0 or self.end <= self.start:
            raise ValueError("invalid expression event time range")
        if self.expression not in EXPRESSIONS:
            raise ValueError("unknown facial expression: " + str(self.expression))
        if not isinstance(self.priority, int) or isinstance(self.priority, bool):
            raise ValueError("expression priority must be an integer")


def sample_expression(t: float, events=(), default: str = "neutral") -> str:
    """Choose the active cue deterministically; highest priority then latest start wins."""
    if not isfinite(t) or t < 0:
        raise ValueError("invalid expression sample time")
    if default not in EXPRESSIONS:
        raise ValueError("unknown default expression: " + str(default))
    active = [event for event in events if event.start <= t < event.end]
    if not active:
        return default
    chosen = max(active, key=lambda event: (event.priority, event.start))
    return chosen.expression
