"""Deterministic procedural motion library. Angles are degrees."""
from math import sin, cos, pi
from .rig import human

def pose(action, t, speed=1):
    if speed <= 0: raise ValueError("speed must be positive")
    t=max(0,t)*speed
    p={}; x=y=0
    if action == "idle":
        p={"torso":2*sin(2*pi*t/2.5),"head":-2*sin(2*pi*t/2.5)}
        y=-2*(1-cos(2*pi*t/2.5))
    elif action in ("walk","run"):
        run=action=="run"; freq=2.8 if run else 1.6
        a=2*pi*freq*t; amp=50 if run else 32
        swing=amp*sin(a)
        p={"torso":12 if run else 3,"thigh_l":swing,"thigh_r":-swing,
           "shin_l":25+25*cos(a),"shin_r":25-25*cos(a),
           "upper_arm_l":-swing,"upper_arm_r":swing,
           "forearm_l":-35 if run else -10,"forearm_r":35 if run else 10}
        x=t*(220 if run else 100); y=-(12 if run else 4)*(1-cos(2*a))
    elif action=="jump":
        u=min(1,t/1.0); x=120*u; y=-110*4*u*(1-u)
        p={"torso":8,"thigh_l":-30*sin(pi*u),"thigh_r":30*sin(pi*u),"shin_l":30*sin(pi*u),"shin_r":-30*sin(pi*u),"upper_arm_l":-40*sin(pi*u),"upper_arm_r":40*sin(pi*u)}
    elif action=="punch":
        u=min(1,t/.65); strike=sin(pi*u)**.7
        p={"torso":-15*strike,"upper_arm_r":100*strike,"forearm_r":-65*strike,"upper_arm_l":-20*strike}
        x=20*strike
    elif action=="hit":
        u=min(1,t/.6); shock=sin(pi*u)
        p={"torso":-30*shock,"head":20*shock,"upper_arm_l":-40*shock,"upper_arm_r":40*shock}
        x=-25*shock
    elif action=="fall":
        u=min(1,t/.8); e=u*u*(3-2*u)
        p={"torso":80*e,"head":-15*e,"thigh_l":-45*e,"thigh_r":30*e,"upper_arm_l":-50*e,"upper_arm_r":60*e}
        x=45*e; y=45*e
    elif action=="talk":
        a=2*pi*3*t; p={"head":3*sin(a),"upper_arm_r":-15+10*sin(a/2),"forearm_r":20}
    else: raise ValueError("unknown action: "+action)
    return {"angles":p,"offset":(x,y),"expression":expression(action,t),"action":action}

def expression(action,t):
    if action=="talk": return {"mood":"neutral","mouth":"open" if sin(2*pi*5*t)>0 else "closed"}
    if action in ("hit","fall"): return {"mood":"pain","mouth":"open"}
    if action=="punch": return {"mood":"angry","mouth":"closed"}
    return {"mood":"neutral","mouth":"closed"}

def sample(action,t,rig=None,root=(0,0),facing=1,speed=1):
    if facing not in (-1,1): raise ValueError("facing must be -1 or 1")
    rig=rig or human(); p=pose(action,t,speed); x,y=p["offset"]
    p["joints"]=rig.joints(p["angles"],(root[0]+facing*x,root[1]+y),facing)
    return p
