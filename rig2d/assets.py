"""Strict JSON asset manifest loader for textured rig parts."""
import json
from pathlib import Path
from PIL import Image
def load_manifest(path):
    path=Path(path).resolve()
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("version")!=1: raise ValueError("unsupported manifest version")
    root=path.parent
    parts=data.get("parts")
    if not isinstance(parts,list): raise ValueError("parts must be a list")
    names=set(); result=[]
    for item in parts:
        name=item["name"]
        if not isinstance(name,str) or not name or name in names: raise ValueError("invalid or duplicate part name")
        names.add(name)
        target=(root/item["texture"]).resolve()
        if not target.is_relative_to(root): raise ValueError("texture escapes asset directory")
        with Image.open(target) as image:
            image.load()
            texture=image.convert("RGBA")
        opacity=float(item.get("opacity",1))
        if not 0<=opacity<=1: raise ValueError("invalid opacity")
        z=item.get("z",0)
        if not isinstance(z,int): raise ValueError("z must be integer")
        result.append((name,texture,z,opacity))
    return sorted(result,key=lambda p:p[2])
