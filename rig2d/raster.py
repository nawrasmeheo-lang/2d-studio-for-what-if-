"""Bridge hierarchical Rig2D deformation to the existing texture rasterizer."""
from dataclasses import dataclass
from PIL import Image
from mesh_skin import Vertex as RasterVertex,render,composite
from .deformation import safe_deform
@dataclass
class Part:
    texture:object
    skin:object
    rig:object
    z:int=0
    visible:bool=True
    opacity:float=1.
    name:str|None=None
    expression:str|None=None
    face_feature:str|None=None
    def render(self,pose,size,quality=2,safe=False):
        if not 0<=self.opacity<=1: raise ValueError("opacity outside 0..1")
        if not self.visible:return Image.new("RGBA",size)
        points=safe_deform(self.skin,self.rig,pose)[0] if safe else self.skin.deform(self.rig,pose)
        rest={str(i):(0,0) for i in range(len(points))}
        target={str(i):(q[0]-v.point[0],q[1]-v.point[1]) for i,(v,q) in enumerate(zip(self.skin.vertices,points))}
        vertices=[RasterVertex(v.point,((str(i),1.),)) for i,v in enumerate(self.skin.vertices)]
        image=render(self.texture,vertices,self.skin.triangles,rest,target,size,quality)
        # If a highly distorted but non-folded pose rasterizes below pixel coverage,
        # fall back to the exact rest mesh instead of returning an invisible actor.
        if safe and image.getchannel("A").getbbox() is None:
            points=self.skin.deform(self.rig,{})
            target={str(i):(q[0]-v.point[0],q[1]-v.point[1]) for i,(v,q) in enumerate(zip(self.skin.vertices,points))}
            image=render(self.texture,vertices,self.skin.triangles,rest,target,size,quality)
        if self.opacity<1:image.putalpha(image.getchannel("A").point(lambda a:round(a*self.opacity)))
        return image
def render_scene(parts,pose,size,quality=2,safe=False):
    return composite(Image.new("RGBA",size),[part.render(pose,size,quality,safe) for part in sorted(parts,key=lambda p:p.z) if part.visible])
