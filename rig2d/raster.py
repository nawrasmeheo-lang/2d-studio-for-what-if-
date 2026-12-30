"""Bridge hierarchical Rig2D deformation to the existing texture rasterizer."""
from dataclasses import dataclass
from PIL import Image
from mesh_skin import Vertex as RasterVertex,render,composite
@dataclass
class Part:
    texture:object
    skin:object
    rig:object
    z:int=0
    visible:bool=True
    opacity:float=1.
    def render(self,pose,size,quality=2):
        if not 0<=self.opacity<=1: raise ValueError("opacity outside 0..1")
        if not self.visible:return Image.new("RGBA",size)
        points=self.skin.deform(self.rig,pose)
        rest={str(i):(0,0) for i in range(len(points))}
        target={str(i):(q[0]-v.point[0],q[1]-v.point[1]) for i,(v,q) in enumerate(zip(self.skin.vertices,points))}
        vertices=[RasterVertex(v.point,((str(i),1.),)) for i,v in enumerate(self.skin.vertices)]
        image=render(self.texture,vertices,self.skin.triangles,rest,target,size,quality)
        if self.opacity<1:image.putalpha(image.getchannel("A").point(lambda a:round(a*self.opacity)))
        return image
def render_scene(parts,pose,size,quality=2):
    return composite(Image.new("RGBA",size),[part.render(pose,size,quality) for part in sorted(parts,key=lambda p:p.z) if part.visible])
