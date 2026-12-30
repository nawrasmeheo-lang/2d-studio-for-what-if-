"""Two-actor cinematic choreography; no dependence on playback order."""
import math
from character_dynamics import attack_envelope, secondary
from character_physics import blend_frames
from character_engine import character_frame

def fight_frame(t,attacker=True,hit_time=1.0):
    if attacker:
        frame=character_frame("attack",min(1,max(0,(t-(hit_time-.45))/.9)),"determined" if False else "angry")
        impulse=attack_envelope(t,hit_time-.45)
        frame["torso_rotation"]+=impulse*.18
        return secondary(frame,t,[{"time":hit_time,"strength":2}])
    frame=character_frame("hurt",min(1,max(0,(t-hit_time)/.7)),"scared") if t>=hit_time else character_frame("block",min(1,t),"angry")
    return secondary(frame,t,[{"time":hit_time,"strength":-3}])
