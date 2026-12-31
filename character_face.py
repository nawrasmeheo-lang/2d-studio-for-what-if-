"""Fast, smoothed facial performance channels and procedural visemes."""
from bisect import bisect_right
from rig2d.viseme_alignment import VISEME_SHAPES

PRESETS={"neutral":(0,0,0,0),"angry":(-.9,-.3,.1,0),"happy":(.4,.9,.1,.3),
"sad":(.7,-.8,0,-.2),"scared":(.9,-.4,.6,.4),"surprised":(1,.2,.8,.8),
"disgust":(-.5,-.7,-.3,-.2),"determined":(-.7,.2,-.2,0),
"confused":(.6,.1,0,0),"tired":(.2,-.2,-.6,-.2)}
VISEMES={**VISEME_SHAPES,"sil":VISEME_SHAPES["SIL"],"A":VISEME_SHAPES["AA"],
"E":VISEME_SHAPES["EH"],"O":(.7,.4,.8,.08,.12),"M":VISEME_SHAPES["M"],"F":VISEME_SHAPES["F"]}
_MOUTH_FIELDS=("mouth","mouth_width","mouth_roundness","mouth_teeth","mouth_tongue")
_TRANSITION_SECONDS=.045

def clamp(x): return max(0.,min(1.,x))
def mix(a,b,u): return a+(b-a)*clamp(u)
def smoothstep(u):
    u=clamp(u)
    return u*u*(3.-2.*u)
def blink(t,period=3.7):
    p=t%period
    return max(0.,1-abs(p-.12)/.12)
def _profile(shape):
    return VISEMES.get(shape,VISEME_SHAPES["SIL"])
def _active_index(t,phonemes):
    """O(log n) lookup; generated cue lists are sorted by start time."""
    if not phonemes: return -1
    index=bisect_right(phonemes,t,key=lambda cue:cue["start"])-1
    if index>=0 and phonemes[index]["start"]<=t<phonemes[index]["end"]:
        return index
    if index>0 and phonemes[index-1]["start"]<=t<phonemes[index-1]["end"]:
        return index-1
    return -1
def face(t,emotions=(),phonemes=(),fallback_mouth=0.):
    values=list(PRESETS["neutral"])
    for e in emotions:
        if e["start"]<=t<=e["end"]:
            fade=max(1e-6,e.get("fade",.12))
            w=min(1.,(t-e["start"])/fade,(e["end"]-t)/fade)*e.get("weight",1)
            values=[mix(a,b,w) for a,b in zip(values,PRESETS[e["name"]])]
    mouth_shape="SIL"
    profile=(clamp(fallback_mouth),.5,.5,0.,0.)
    index=_active_index(t,phonemes)
    if index>=0:
        active=phonemes[index]
        mouth_shape=active["shape"]
        target=_profile(mouth_shape)
        if index>0 and t-active["start"]<_TRANSITION_SECONDS:
            previous=_profile(phonemes[index-1]["shape"])
            u=smoothstep((t-active["start"])/_TRANSITION_SECONDS)
            profile=tuple(mix(a,b,u) for a,b in zip(previous,target))
        else:
            profile=target
    result=dict(zip(("brow","smile","eye_open","jaw"),values))
    result.update(dict(zip(_MOUTH_FIELDS,(clamp(profile[0]),*profile[1:]))))
    result.update(mouth_shape=mouth_shape,blink=blink(t))
    return result
def apply_face(frame,t,emotions=(),phonemes=()):
    out=dict(frame)
    controls=face(t,emotions,phonemes,frame.get("mouth",0))
    out["face_channels"]=controls
    for key in (*_MOUTH_FIELDS,"mouth_shape","blink"): out[key]=controls[key]
    return out
