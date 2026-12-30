from pathlib import Path
from scene_engine import plan_scene
from scene_renderer import render_frame, transition

def test_scene():
    scene=plan_scene("dark",3,[
        {"name":"king","action":"idle","expression":"angry","start":(.3,.8),"end":(.4,.8)},
        {"name":"guard","action":"run","expression":"scared","start":(.9,.8),"end":(.65,.8)}
    ],"tense")
    a=render_frame(scene,0)
    b=render_frame(scene,1.5)
    c=transition(a,b,.5)
    assert a.size==(640,360) and a.tobytes()!=b.tobytes()
    assert c.size==a.size

if __name__=="__main__":
    test_scene()
    print("Scene smoke test passed")
