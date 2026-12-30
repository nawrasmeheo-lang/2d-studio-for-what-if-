"""Generate a dependency-free SVG contact sheet: python examples/preview.py"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ash_animation import human, sample
from xml.sax.saxutils import escape
rig=human()
actions=("idle","walk","run","jump","punch","hit","fall","talk")
out=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="480" viewBox="0 0 960 480"><rect width="960" height="480" fill="#181b24"/>']
for i,act in enumerate(actions):
    ox=(i%4)*240+95; oy=(i//4)*240+145
    p=sample(act,.25,rig,(ox,oy))
    out.append(f'<text x="{ox-60}" y="{oy+75}" fill="white" font-size="16">{escape(act)}</text>')
    for n,(a,b,_) in p["joints"].items():
        w=rig.parts[n].width
        if n=="head":
            out.append(f'<circle cx="{b[0]:.2f}" cy="{b[1]:.2f}" r="{w/2:.2f}" fill="#e5c49c"/>')
        else:
            out.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#e5c49c" stroke-width="{w}" stroke-linecap="round"/>')
out.append("</svg>")
Path("preview.svg").write_text("".join(out),encoding="utf-8")
