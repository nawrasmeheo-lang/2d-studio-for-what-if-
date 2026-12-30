"""Layered performance director for procedural character animation."""
import math
from character_engine import character_frame, smooth, clamp, ACTIONS, EXPRESSIONS

class Performance:
    def __init__(self, clips, expressions=(), speech=()):
        self.clips=sorted(clips,key=lambda c:c["start"])
        self.expressions=sorted(expressions,key=lambda c:c["start"])
        self.speech=list(speech)
        for c in self.clips:
            if c["action"] not in ACTIONS or c["end"]<=c["start"]:
                raise ValueError("Invalid motion clip")
    def sample_smooth(self,t,transition=.12):
        """Crossfade adjacent motion clips around a boundary; pure random-access evaluation."""
        from character_physics import blend_frames
        if transition<=0: return self.sample(t)
        for a,b in zip(self.clips,self.clips[1:]):
            boundary=b["start"]
            if abs(a["end"]-boundary)<1e-8 and boundary-transition<=t<=boundary+transition:
                # Evaluate each clip on its own local timeline rather than mutating the director.
                def clip_frame(c,at):
                    local=max(0.,at-c["start"]); duration=c["end"]-c["start"]
                    phase=local if c["action"] in ("walk","run","idle") else min(1.,local/duration)
                    frame=character_frame(c["action"],phase)
                    frame["x"]=c.get("from",0.)+(c.get("to",c.get("from",0.))-c.get("from",0.))*smooth(min(1.,local/duration))
                    return frame
                left=clip_frame(a,t); right=clip_frame(b,t)
                out=blend_frames(left,right,(t-boundary+transition)/(2*transition))
                semantic=self.sample(t)
                out["expression"]=semantic["expression"]; out["mouth"]=semantic["mouth"]; out["blink"]=semantic["blink"]
                return out
        return self.sample(t)

    def sample_locked(self,t):
        """Render-ready sample with deterministic locomotion foot locking."""
        from character_locomotion import decorate_performance
        return decorate_performance(self,t)

    def sample(self,t):
        active=[c for c in self.clips if c["start"]<=t<c["end"]]
        c=active[-1] if active else None
        if c:
            duration=c["end"]-c["start"]
            local=t-c["start"]
            action=c["action"]
            phase=local if action in ("walk","run","idle") else local/duration
        else: action="idle"; phase=t
        expression=next((e["expression"] for e in reversed(self.expressions) if e["start"]<=t<e["end"]),"neutral")
        if expression not in EXPRESSIONS: expression="neutral"
        mouth=max((level for start,end,level in self.speech if start<=t<end),default=0.)
        frame=character_frame(action,phase,expression,mouth)
        if c and "from" in c and "to" in c:
            u=smooth(local/duration)
            frame["x"]=c["from"]+(c["to"]-c["from"])*u
        else: frame["x"]=0.
        return frame

def fight_sequence():
    return Performance([
        {"action":"idle","start":0,"end":.6},
        {"action":"run","start":.6,"end":1.6,"from":0,"to":80},
        {"action":"attack","start":1.6,"end":2.5},
        {"action":"block","start":2.5,"end":3.2},
        {"action":"hurt","start":3.2,"end":4},
        {"action":"fall","start":4,"end":5}],
        [{"expression":"angry","start":0,"end":3.2},{"expression":"scared","start":3.2,"end":5}])
