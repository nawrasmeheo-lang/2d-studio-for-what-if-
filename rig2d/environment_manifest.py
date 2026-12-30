"""Load portable environment manifests without story-specific assumptions."""
import json
from pathlib import Path
from .environment import Environment,Layer

def load_environment(path):
    path=Path(path).resolve()
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("version")!=1: raise ValueError("unsupported environment version")
    root=path.parent
    layers=[]
    for item in data["layers"]:
        target=(root/item["asset"]).resolve()
        if not target.is_relative_to(root): raise ValueError("asset escapes root")
        layers.append(Layer(item["asset"],item.get("depth",1.),tuple(item.get("offset",(0,0))),item.get("opacity",1.)))
    return Environment(tuple(data["size"]),tuple(layers),{name:tuple(point) for name,point in data.get("anchors",{}).items()})
