"""Render addon-deformed textured parts through the existing rasterizer."""
from PIL import Image
from mesh_skin import Vertex as RasterVertex, render, composite
from .deformation import inspect_mesh, safe_deform

def render_character(session, character, pose, size, quality=2, safe=True):
    layers=[]
    for part in sorted(character.parts,key=lambda p:p.z):
        if not part.visible: continue
        if not 0<=part.opacity<=1: raise ValueError("invalid opacity")
        points=session.deform(part.rig,part.skin,pose)
        if safe:
            report=inspect_mesh(part.skin,points)
            if not report.valid or report.stretched:
                points=safe_deform(part.skin,part.rig,pose)[0]
        vertices=[RasterVertex(v.point,((str(i),1.),)) for i,v in enumerate(part.skin.vertices)]
        rest={str(i):(0,0) for i in range(len(points))}
        target={str(i):(q[0]-v.point[0],q[1]-v.point[1]) for i,(v,q) in enumerate(zip(part.skin.vertices,points))}
        layer=render(part.texture,vertices,part.skin.triangles,rest,target,size,quality)
        if part.opacity<1: layer.putalpha(layer.getchannel("A").point(lambda a:round(a*part.opacity)))
        layers.append(layer)
    return composite(Image.new("RGBA",size),layers)
