"""World-space radial lights composited as a screen-space light map."""
from dataclasses import dataclass
from math import hypot, isfinite
from PIL import Image, ImageChops

@dataclass(frozen=True)
class PointLight:
    position: tuple
    radius: float
    color: tuple = (255,255,255)
    intensity: float = 1.
    def __post_init__(self):
        if len(self.position)!=2 or not all(isfinite(x) for x in self.position):
            raise ValueError("invalid position")
        if not isfinite(self.radius) or self.radius<=0:
            raise ValueError("invalid radius")
        if len(self.color)!=3 or any(type(x) is not int or not 0<=x<=255 for x in self.color):
            raise ValueError("invalid color")
        if not isfinite(self.intensity) or not 0<=self.intensity<=1:
            raise ValueError("invalid intensity")

def light_map(viewport, camera, lights):
    """Additive radial light map, black outside all light radii."""
    w,h=viewport
    if type(w) is not int or type(h) is not int or w<=0 or h<=0:
        raise ValueError("invalid viewport")
    out=Image.new("RGB",viewport)
    for light in lights:
        if not isinstance(light,PointLight): raise TypeError("invalid light")
        x,y=camera.project(light.position,viewport)
        radius=light.radius*camera.zoom
        if not all(isfinite(v) for v in (x,y,radius)):
            raise ValueError("light transform overflow")
        left=max(0,int(x-radius)); top=max(0,int(y-radius))
        right=min(w,int(x+radius)+1); bottom=min(h,int(y+radius)+1)
        if left>=right or top>=bottom: continue
        patch=Image.new("RGB",(right-left,bottom-top))
        pixels=[]
        for py in range(top,bottom):
            for px in range(left,right):
                f=max(0.,1-hypot(px-x,py-y)/radius)**2*light.intensity
                pixels.append(tuple(round(c*f) for c in light.color))
        patch.putdata(pixels)
        layer=Image.new("RGB",viewport)
        layer.paste(patch,(left,top))
        out=ImageChops.add(out,layer)
    return out

def illuminate(image, camera, lights, ambient=(255,255,255)):
    """Multiply straight RGB by ambient plus light; preserve original alpha."""
    if len(ambient)!=3 or any(type(v) is not int or not 0<=v<=255 for v in ambient):
        raise ValueError("invalid ambient")
    rgba=image.convert("RGBA")
    illumination=ImageChops.add(light_map(rgba.size,camera,lights),Image.new("RGB",rgba.size,ambient))
    rgb=ImageChops.multiply(rgba.convert("RGB"),illumination)
    rgb.putalpha(rgba.getchannel("A"))
    return rgb
