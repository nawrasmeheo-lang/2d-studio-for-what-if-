"""Automatic two-actor combat staging with explicit contact events.

Coordinates are scene-local pixels. Rendering adapters decide how to map them.
Pure evaluation permits frame seeking and deterministic exports.
"""
import math
from dataclasses import dataclass
from character_combat import fight_frame
from character_dynamics import Capsule,capsules_overlap

@dataclass(frozen=True)
class Strike:
    start: float
    impact: float
    end: float
    attacker: str="a"
    power: float=1.
    def __post_init__(self):
        if not self.start<self.impact<self.end: raise ValueError("Invalid strike timing")
        if self.attacker not in ("a","b"): raise ValueError("Invalid actor")

def ease(x):
    x=max(0.,min(1.,x)); return x*x*(3-2*x)

def combat_scene(t,events,distance=110.):
    """Return both poses, positions and impact intensity."""
    a=fight_frame(-10); b=fight_frame(-10,False)
    positions={"a":-distance/2,"b":distance/2}
    impact=0.
    for e in sorted(events,key=lambda e:e.start):
        if not e.start<=t<=e.end: continue
        approach=ease((t-e.start)/(e.impact-e.start))
        recovery=ease((t-e.impact)/(e.end-e.impact))
        proximity=1-recovery if t>=e.impact else approach
        positions[e.attacker]=(-1 if e.attacker=="a" else 1)*(distance/2-25*proximity)
        hit=e.power*math.exp(-18*abs(t-e.impact)) if t>=e.impact else 0.
        impact=max(impact,hit)
        attack=fight_frame(t,True,e.impact); defend=fight_frame(t,False,e.impact)
        if e.attacker=="a": a,b=attack,defend
        else: b,a=attack,defend
    return {"a":a,"b":b,"positions":positions,"impact":impact}

def strike_contact(hand_start,hand_end,target_start,target_end,hand_radius=6,target_radius=12):
    """Geometric overlap helper; caller supplies world-space points."""
    return capsules_overlap(Capsule(hand_start,hand_end,hand_radius),Capsule(target_start,target_end,target_radius))
