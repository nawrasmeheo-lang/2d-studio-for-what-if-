"""Engine-native textured character assembly without external animation software."""
import json
from pathlib import Path
from PIL import Image
from .core import Bone, Rig, Transform
from .auto_mesh import grid_skin
from .raster import Part, render_scene

class Character:
    def __init__(self,rig,parts):
        self.rig=rig
        self.parts=tuple(parts)
    def render(self,pose,size,quality=2,safe=False):
        return render_scene(self.parts,pose,size,quality,safe)
    def render_motion(self,t,size,events=(),cues=(),poses=None,quality=2,safe=True):
        from .motion_controller import MotionController
        pose=MotionController(self.rig,poses).sample(t,events,cues)
        return self.render(pose,size,quality,safe)

def load_character(path):
    """Load version 1 JSON with rest bones and automatically weighted PNG parts."""
    path=Path(path).resolve()
    root=path.parent
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("version")!=1: raise ValueError("unsupported character version")
    bones=[]
    for b in data["bones"]:
        rest=b.get("rest",{})
        if set(rest)-{"x","y","rotation","sx","sy"}: raise ValueError("unknown transform property")
        bones.append(Bone(b["name"],b.get("parent"),Transform(**rest)))
    rig=Rig(bones)
    parts=[]; names=set()
    for p in data["parts"]:
        name=p["name"]
        if not isinstance(name,str) or not name or name in names: raise ValueError("duplicate or invalid part")
        names.add(name)
        target=(root/p["texture"]).resolve()
        if not target.is_relative_to(root): raise ValueError("texture escapes character directory")
        with Image.open(target) as source:
            source.load()
            image=source.convert("RGBA")
        step=p.get("step",8)
        skin=grid_skin(image,rig,step,p.get("threshold",8),p.get("max_weights",4))
        opacity=float(p.get("opacity",1))
        if not 0<=opacity<=1: raise ValueError("invalid opacity")
        z=p.get("z",0)
        if not isinstance(z,int): raise ValueError("z must be integer")
        parts.append(Part(image,skin,rig,z,p.get("visible",True),opacity))
    return Character(rig,sorted(parts,key=lambda p:p.z))
