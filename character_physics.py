"""Backend-independent rig utilities for automatic character motion."""
import math

def clamp(x,a,b): return max(a,min(b,x))
def ik_two_bone(root,target,l1,l2,bend=1):
    """Solve reachable two-link chain, projecting unreachable targets."""
    x,y=target[0]-root[0],target[1]-root[1]
    d=math.hypot(x,y)
    lo=abs(l1-l2)+1e-7; hi=l1+l2-1e-7
    d2=clamp(d,lo,hi)
    direction=math.atan2(y,x)
    offset=math.acos(clamp((l1*l1+d2*d2-l2*l2)/(2*l1*d2),-1,1))
    a=direction+bend*offset
    joint=(root[0]+l1*math.cos(a),root[1]+l1*math.sin(a))
    end=(root[0]+d2*math.cos(direction),root[1]+d2*math.sin(direction))
    return joint,end

def mix(a,b,u):
    u=clamp(u,0,1); u=u*u*(3-2*u)
    return a+(b-a)*u

def blend_frames(a,b,u):
    """Blend continuous channels; switch semantic expression at midpoint."""
    out=dict(a)
    for key in ("root_y","mouth","facing","torso_rotation","blink","x"):
        if key in a and key in b: out[key]=mix(a[key],b[key],u)
    if "joints" in a and "joints" in b:
        out["joints"]={k:mix(v,b["joints"][k],u) for k,v in a["joints"].items()}
        j=out["joints"]; out["angles"]=(j["upper_arm_l"],j["upper_arm_r"],j["thigh_l"],j["thigh_r"])
    if u>=.5: out["expression"]=b["expression"]
    return out

def foot_contact(phase,side):
    """Continuous stance confidence, opposite phase per leg."""
    p=(phase+(0 if side=="l" else .5))%1
    if p<.45: return 1.
    if p<.5: return 1-(p-.45)/.05
    if p<.9: return 0.
    return (p-.9)/.1

def plant_feet(points,ground,contacts,upper=30,lower=30):
    """Correct planted leg endpoints to a ground plane."""
    out=dict(points)
    for side in ("l","r"):
        hip=out["hip"]; foot=out["foot_"+side]; c=contacts.get(side,0)
        target=(foot[0],mix(foot[1],ground,c))
        knee,end=ik_two_bone(hip,target,upper,lower,-1 if side=="l" else 1)
        out["knee_"+side]=knee; out["foot_"+side]=end
    return out

def follow_through(t,frequency=4,damping=5):
    """Damped secondary motion following an impulse."""
    t=max(0,t)
    return math.exp(-damping*t)*math.sin(frequency*t)

def face_controls(expression,mouth=0,blink=0):
    presets={"neutral":(0,0),"angry":(-.8,.2),"happy":(.5,.9),"sad":(.6,-.7),"scared":(.8,-.2),"surprised":(1,.3)}
    brow,smile=presets[expression]
    return {"brow":brow,"smile":smile,"mouth":clamp(mouth,0,1),"eyes":1-clamp(blink,0,1)}
