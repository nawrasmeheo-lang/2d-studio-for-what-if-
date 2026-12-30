"""Procedural articulated 2D animation; radians, screen coordinates."""
import math
TAU=2*math.pi
EXPRESSIONS={"neutral","angry","happy","sad","scared","surprised"}
ACTIONS={"idle","walk","run","jump","attack","hurt","sit","turn","crouch","fall","block"}
def clamp(x): return max(0.,min(1.,x))
def smooth(x):
    x=clamp(x); return x*x*(3-2*x)
def interpolate(a,b,u): return a+(b-a)*smooth(u)
def blend(a,b,u): return tuple(interpolate(x,y,u) for x,y in zip(a,b))
def angle(a,b,u): return a+((b-a+math.pi)%TAU-math.pi)*smooth(u)
def keyframes(keys,t):
    if t<=keys[0][0]: return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            u=(t-a)/(b-a)
            return blend(x,y,u) if isinstance(x,tuple) else interpolate(x,y,u)
    return keys[-1][1]
def limb(origin,rotation,length):
    return (origin[0]+math.sin(rotation)*length,origin[1]+math.cos(rotation)*length)
def gait(phase,run=False):
    s=math.sin(phase); c=math.cos(phase)
    stride=1.05 if run else .65
    left=stride*s; right=-left
    return (left,right,max(0,-s)*.85,max(0,s)*.85,-left*.8,-right*.8,max(0,s)*.9,max(0,-s)*.9),abs(c)*(5 if run else 2)
def action_pose(action,t):
    if action in ("walk","run"):
        return gait(TAU*t*(2.5 if action=="run" else 1.5),action=="run")
    neutral=(0,)*8
    poses={
      "jump":[(0,neutral),(.25,(-.5,.5,0,0,-.4,.4,.6,.6)),(.5,(-1.3,1.3,0,0,-.8,.8,1,1)),(.8,(-.5,.5,0,0,-.3,.3,.3,.3)),(1,neutral)],
      "attack":[(0,neutral),(.25,(.7,-1.4,0,1.3,-.3,.3,0,.3)),(.45,(.2,-2.5,0,.2,.6,-.6,.3,0)),(.7,(0,-1,0,.5,0,0,0,0)),(1,neutral)],
      "hurt":[(0,neutral),(.15,(1.3,-.8,0,0,-.7,.7,0,0)),(.5,(.7,-.4,0,0,-.3,.3,0,0)),(1,neutral)],
      "block":[(0,neutral),(.2,(-1.8,-1.4,1.3,1.3,-.2,.2,.3,.3)),(1,(-1.8,-1.4,1.3,1.3,-.2,.2,.3,.3))],
      "crouch":[(0,neutral),(1,(.2,-.2,0,0,-1.1,1.1,1.5,1.5))],
      "sit":[(0,neutral),(1,(.2,-.2,0,0,-1.3,-1.3,1.5,1.5))],
      "fall":[(0,neutral),(.4,(1.2,-1.2,0,0,-.5,.5,0,0)),(1,(1.5,-1.5,0,0,-1.4,-1.4,1.5,1.5))],
      "turn":[(0,neutral),(.5,(.1,-.1,0,0,.1,-.1,0,0)),(1,neutral)]}
    if action=="idle": return ((.04*math.sin(t*2),-.04*math.sin(t*2),0,0,0,0,0,0),0)
    u=clamp(t)
    pose=keyframes(poses[action],u)
    bob=-math.sin(math.pi*u)*32 if action=="jump" else 15*smooth(u) if action=="crouch" else 25*smooth(u) if action in ("sit","fall") else 0
    return pose,bob
def character_frame(action,time,expression="neutral",speech=0.0):
    if action not in ACTIONS: raise ValueError("Unknown action: "+str(action))
    if expression not in EXPRESSIONS: raise ValueError("Unknown expression: "+str(expression))
    t=max(0.,float(time)); p,bob=action_pose(action,t)
    return {"angles":(p[0],p[1],p[4],p[5]),"joints":dict(zip(("upper_arm_l","upper_arm_r","forearm_l","forearm_r","thigh_l","thigh_r","shin_l","shin_r"),p)),
            "root_y":bob,"expression":expression,"mouth":clamp(float(speech)),
            "facing":math.cos(math.pi*clamp(t)) if action=="turn" else 1.,
            "torso_rotation":math.pi/2*smooth(t) if action=="fall" else -.15*math.sin(t*math.pi) if action in ("jump","hurt") else 0.,
            "blink":max(0.,1-abs((t%3.7)-.12)/.12)}
def skeleton(frame):
    """Return named points in local coordinates, feet near y=0."""
    j=frame["joints"]; hip=(0,-30); neck=(0,-60)
    points={"hip":hip,"neck":neck,"head":(0,-72)}
    for side in ("l","r"):
        for start,end,key,length in (("neck","elbow","upper_arm",27),("elbow","hand","forearm",27),("hip","knee","thigh",30),("knee","foot","shin",30)):
            origin=points[start] if start in points else points[start+"_"+side]
            points[end+"_"+side]=limb(origin,j[key+"_"+side],length)
    return points
