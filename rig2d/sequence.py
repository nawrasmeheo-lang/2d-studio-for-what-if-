"""Export a numbered PNG sequence without retaining frames in memory."""
from pathlib import Path
import json
from math import isfinite

def export_sequence(player,directory,duration,fps,size,quality=2,safe=True):
    if not isfinite(duration) or duration<=0 or not 1<=fps<=240:raise ValueError("invalid timing")
    if len(size)!=2 or any(not isinstance(x,int) or x<=0 for x in size):raise ValueError("invalid dimensions")
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    count=int(duration*fps)
    manifest={"version":1,"fps":fps,"width":size[0],"height":size[1],"frames":count,"pattern":"frame_%06d.png"}
    # Stage manifest only after successful frame generation.
    for i,frame in enumerate(player.frames(duration,fps,size,quality,safe)):
        temp=directory/f".frame_{i:06d}.tmp"
        try:
            frame.save(temp,format="PNG")
            temp.replace(directory/f"frame_{i:06d}.png")
        finally:
            temp.unlink(missing_ok=True)
    tmp=directory/".sequence.json.tmp"
    try:
        tmp.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        tmp.replace(directory/"sequence.json")
    finally:tmp.unlink(missing_ok=True)
    return manifest
