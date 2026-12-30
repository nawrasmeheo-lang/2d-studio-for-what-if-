"""Offline procedural motion benchmark. Run: python benchmark_character.py"""
import json
from character_engine import skeleton
from character_locomotion import decorate_performance,stance
from character_quality import report
from performance_compiler import compile_story

def benchmark(text="يركض بغضب. يهاجم. يسقط.",fps=30):
    p,duration=compile_story(text)
    samples=[]
    for i in range(int(duration*fps)):
        t=i/fps
        active=next((c for c in p.clips if c["start"]<=t<c["end"]),None)
        f=decorate_performance(p,t)
        phase=(t-active["start"])*(2.5 if active["action"]=="run" else 1.5) if active and active["action"] in ("walk","run") else 0
        contacts={s:stance(phase+offset) if active and active["action"] in ("walk","run") else 0 for s,offset in (("l",0),("r",.5))}
        samples.append(dict(time=t,x=f["x"],points=f.get("skeleton_override") or skeleton(f),contacts=contacts))
    return report(samples)
if __name__=="__main__": print(json.dumps(benchmark(),indent=2))
