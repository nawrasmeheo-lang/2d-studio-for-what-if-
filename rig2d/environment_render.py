"""Layer compositor for story-independent Pillow environments."""
from pathlib import Path
from PIL import Image
from .environment import Environment, Layer

class EnvironmentRenderer:
    def __init__(self, root):
        self.root=Path(root).resolve()
        self.cache={}
    def image(self,asset):
        if asset not in self.cache:
            path=(self.root/asset).resolve()
            if not path.is_relative_to(self.root): raise ValueError("asset escapes root")
            with Image.open(path) as source:
                self.cache[asset]=source.convert("RGBA").copy()
        return self.cache[asset]
    def render(self,environment,camera=(0.,0.),background=(0,0,0,0)):
        if not isinstance(environment,Environment): raise TypeError("environment required")
        out=Image.new("RGBA",environment.size,background)
        for layer,offset in environment.projected_layers(camera):
            if layer.opacity==0: continue
            source=self.image(layer.asset)
            if layer.opacity<1:
                source=source.copy()
                source.putalpha(source.getchannel("A").point(lambda a:round(a*layer.opacity)))
            out.alpha_composite(source,(round(offset[0]),round(offset[1])))
        return out
    def clear(self):
        self.cache.clear()
