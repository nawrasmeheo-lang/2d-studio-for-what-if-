"""Transparent sprite part loader and affine two-point bone mapping.

Pillow only. Asset manifests are data, never executable code.
"""
import json
import math
from pathlib import Path
from PIL import Image

class SpriteRig:
    def __init__(self,root,manifest):
        self.root=Path(root).resolve()
        self.parts=[]
        for item in manifest["parts"]:
            path=(self.root/item["file"]).resolve()
            if not path.is_relative_to(self.root): raise ValueError("Asset escapes rig directory")
            im=Image.open(path).convert("RGBA")
            if im.width*im.height>16_000_000: raise ValueError("Sprite too large")
            self.parts.append((item,im))
    @classmethod
    def load(cls,root):
        root=Path(root)
        return cls(root,json.loads((root/"rig.json").read_text(encoding="utf-8")))
    def draw(self,canvas,points,origin=(0,0),scale=1):
        for part,im in self.parts:
            a,b=points[part["start"]],points[part["end"]]
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=math.hypot(dx,dy)
            if length<1e-6: continue
            width=max(1,round(im.width*scale*part.get("width",1)))
            height=max(1,round(length*scale))
            layer=im.resize((width,height),Image.Resampling.BICUBIC)
            angle=-math.degrees(math.atan2(-dx,dy))
            rotated=layer.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
            mid=((a[0]+b[0])*scale/2+origin[0],(a[1]+b[1])*scale/2+origin[1])
            xy=(round(mid[0]-rotated.width/2),round(mid[1]-rotated.height/2))
            if canvas.mode=="RGBA": canvas.alpha_composite(rotated,xy)
            else: canvas.paste(rotated,xy,rotated)

def draw_mesh(canvas,texture,vertices,triangles):
    """Piecewise affine texture mapping, using Pillow's inverse affine transform."""
    from PIL import ImageDraw
    for tri in triangles:
        src=[vertices[i][0] for i in tri]; dst=[vertices[i][1] for i in tri]
        def matrix(p):
            (x1,y1),(x2,y2),(x3,y3)=p
            return [[x1,y1,1],[x2,y2,1],[x3,y3,1]]
        m=matrix(dst)
        det=(m[0][0]*(m[1][1]-m[2][1])+m[1][0]*(m[2][1]-m[0][1])+m[2][0]*(m[0][1]-m[1][1]))
        if abs(det)<1e-8: continue
        def solve(vals):
            # Cramer's rule
            def determinant(a):
                return a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[2][1])-a[0][1]*(a[1][0]*a[2][2]-a[1][2]*a[2][0])+a[0][2]*(a[1][0]*a[2][1]-a[1][1]*a[2][0])
            return [determinant([[vals[i] if j==k else m[i][j] for j in range(3)] for i in range(3)])/det for k in range(3)]
        coeff=solve([p[0] for p in src])+solve([p[1] for p in src])
        warped=texture.transform(canvas.size,Image.Transform.AFFINE,coeff,resample=Image.Resampling.BICUBIC)
        mask=Image.new("L",canvas.size)
        ImageDraw.Draw(mask).polygon(dst,fill=255)
        if warped.mode!="RGBA": warped=warped.convert("RGBA")
        mask=__import__("PIL.ImageChops",fromlist=["multiply"]).multiply(mask,warped.getchannel("A"))
        canvas.paste(warped,(0,0),mask)
