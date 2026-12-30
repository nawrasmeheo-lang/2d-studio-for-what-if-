"""Deterministic dialogue envelopes for the procedural silhouette puppet."""
import math

def _clamp(x): return max(0.,min(1.,x))
def _smooth(x):
    x=_clamp(x); return x*x*(3-2*x)
def speech_envelope(time,cues,fade=.12):
    """Cues are (start,end,level); smooth both ends and combine overlaps."""
    level=0.
    for start,end,weight in cues:
        if end<=start or not start<=time<=end: continue
        edge=min(fade,(end-start)/2)
        w=min(_smooth((time-start)/edge),_smooth((end-time)/edge)) if edge>0 else 1.
        level=max(level,_clamp(weight)*w)
    return level

def dialogue_frame(frame,time,cues=()):
    out=dict(frame); level=speech_envelope(time,cues)
    if level<=0: return out
    # Stylized fallback, not phoneme-accurate lip sync.
    syllable=.35+.65*abs(math.sin(time*8.7))
    out['mouth']=max(out.get('mouth',0.),level*syllable)
    expr=out.get('expression','neutral')
    out['gesture']='fist' if expr in ('angry','determined') else 'point' if expr in ('surprised','confused') else 'open'
    out['acting_weight']=level
    return out
