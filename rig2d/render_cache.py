"""Render-only texture cache and reusable part renderer for repeated frames."""
from PIL import Image
from .deformation import safe_deform
from .core import apply
from mesh_skin import Vertex as RasterVertex,render,composite

class RenderCache:
    """Caches immutable rest geometry and raster vertices, never animated pixels."""
    def __init__(self):self.entries={}
    def clear(self):self.entries.clear()
    def prepare(self,part):
        key=id(part)
        if key not in self.entries:
            vertices=tuple(RasterVertex(v.point,((str(i),1.),)) for i,v in enumerate(part.skin.vertices))
            rest={str(i):(0,0) for i in range(len(vertices))}
            self.entries[key]=(part,vertices,rest)
        return self.entries[key][1:]
    def render(self,part,pose,size,quality=2,safe=True):
        if not part.visible:return Image.new("RGBA",size)
        if not 0<=part.opacity<=1:raise ValueError("invalid opacity")
        vertices,rest=self.prepare(part)
        points=safe_deform(part.skin,part.rig,pose)[0] if safe else part.skin.deform(part.rig,pose)
        target={str(i):(q[0]-v.point[0],q[1]-v.point[1]) for i,(v,q) in enumerate(zip(part.skin.vertices,points))}
        image=render(part.texture,vertices,part.skin.triangles,rest,target,size,quality)
        if part.opacity<1:image.putalpha(image.getchannel("A").point(lambda a:round(a*part.opacity)))
        return image
    def scene(self,parts,pose,size,quality=2,safe=True):
        return composite(Image.new("RGBA",size),[self.render(p,pose,size,quality,safe) for p in sorted(parts,key=lambda p:p.z) if p.visible])
