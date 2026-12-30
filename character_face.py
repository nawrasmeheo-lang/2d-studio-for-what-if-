"""Continuous face performance channels and procedural visemes."""
import math
PRESETS={
"neutral":(0,0,0,0),"angry":(-.9,-.3,.1,0),"happy":(.4,.9,.1,.3),
"sad":(.7,-.8,0,-.2),"scared":(.9,-.4,.6,.4),
"surprised":(1,.2,.8,.8),"disgust":(-.5,-.7,-.3,-.2),
"determined":(-.7,.2,-.2,0),"confused":(.6,.1,0,0),
"tired":(.2,-.2,-.6,-.2)}
VISEMES={"sil":(0,0),"A":(.9,.7),"E":(.45,1),"O":(.7,.4),"M":(.02,.6),"F":(.15,.8)}
def clamp(x): return max(0.,min(1.,x))
def mix(a,b,u): return a+(b-a)*clamp(u)
def blink(t,period=3.7):
    p=t%period
    return max(0.,1-abs(p-.12)/.12)
def face(t,emotions=(),phonemes=(),fallback_mouth=0.):
    values=list(PRESETS["neutral"])
    for e in emotions:
        if e["start"]<=t<=e["end"]:
            fade=max(1e-6,e.get("fade",.12))
            w=min(1.,(t-e["start"])/fade,(e["end"]-t)/fade)*e.get("weight",1)
            values=[mix(a,b,w) for a,b in zip(values,PRESETS[e["name"]])]
    opening,width=fallback_mouth,.5
    for p in phonemes:
        if p["start"]<=t<=p["end"]:
            opening,width=VISEMES[p["shape"]]
    return dict(zip(("brow","smile","eye_open","jaw"),values),mouth=clamp(opening),mouth_width=width,blink=blink(t))
def apply_face(frame,t,emotions=(),phonemes=()):
    out=dict(frame)
    controls=face(t,emotions,phonemes,frame.get("mouth",0))
    out["face_channels"]=controls
    out["mouth"]=controls["mouth"]
    out["blink"]=controls["blink"]
    return out
