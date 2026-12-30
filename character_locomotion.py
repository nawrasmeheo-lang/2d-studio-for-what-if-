"""Deterministic world-space foot locking for procedural locomotion.

sample(t) returns a character_engine frame, including world x.
All geometry is in character-local screen units; no mutable playback state.
"""
import math
from character_engine import skeleton, smooth
from character_physics import ik_two_bone

def stance(phase):
    p=phase%1.0
    if p<.08: return smooth(p/.08)
    if p<.42: return 1.
    if p<.5: return smooth((.5-p)/.08)
    return 0.

def locomotion_frame(sample,t,action,start=0.,ground=0.):
    """Lock stance feet to touchdown world positions. Safe for random frame access."""
    frame=dict(sample(t))
    if action not in ("walk","run"): return frame
    hz=2.5 if action=="run" else 1.5
    phase=max(0.,t-start)*hz
    points=skeleton(frame)
    x=float(frame.get("x",0.))
    # Gait bob in the original engine has positive screen y; lift instead.
    frame["root_y"]=-abs(frame.get("root_y",0.))
    for side,offset in (("l",0.),("r",.5)):
        p=phase+offset
        cycle=math.floor(p)
        weight=stance(p)
        if not weight: continue
        # Touchdown anchor from the same cycle, independent of evaluation order.
        touchdown=start+(cycle-offset+.08)/hz
        touchdown=max(start,min(t,touchdown))
        base=sample(touchdown)
        basefoot=skeleton(base)["foot_"+side]
        anchor_x=float(base.get("x",0.))+basefoot[0]
        foot=points["foot_"+side]
        target=(foot[0]+weight*(anchor_x-x-foot[0]),
                foot[1]+weight*(ground-frame["root_y"]-foot[1]))
        knee,end=ik_two_bone(points["hip"],target,30.,30.,-1 if side=="l" else 1)
        points["knee_"+side]=knee
        points["foot_"+side]=end
    frame["skeleton_override"]=points
    return frame

def decorate_performance(performance,t):
    """Apply only to active locomotion; preserve all other actions."""
    active=[c for c in performance.clips if c["start"]<=t<c["end"]]
    if not active: return performance.sample(t)
    c=active[-1]
    return locomotion_frame(performance.sample_smooth,t,c["action"],c["start"])
