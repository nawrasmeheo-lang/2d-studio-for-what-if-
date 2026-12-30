"""Story-independent, linear-light color grading for Pillow RGBA frames."""
from dataclasses import dataclass
from math import isfinite
from PIL import Image

def _linear(x):
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4

def _srgb(x):
    x = max(0., min(1., x))
    return 12.92*x if x <= .0031308 else 1.055*x**(1/2.4)-.055

@dataclass(frozen=True)
class Grade:
    exposure: float = 0.
    tint: tuple = (1., 1., 1.)
    saturation: float = 1.
    def __post_init__(self):
        if not isfinite(self.exposure) or not -16 <= self.exposure <= 16:
            raise ValueError("exposure must be finite and between -16 and 16")
        if len(self.tint) != 3 or any(not isfinite(x) or not 0 <= x <= 4 for x in self.tint):
            raise ValueError("invalid tint")
        if not isfinite(self.saturation) or not 0 <= self.saturation <= 4:
            raise ValueError("invalid saturation")

def apply_grade(image, grade):
    """Preserve alpha; exposure is measured in photographic stops."""
    if not isinstance(image, Image.Image) or not isinstance(grade, Grade):
        raise TypeError("expected Pillow image and Grade")
    image = image.convert("RGBA")
    if grade == Grade():
        return image.copy()
    lut = tuple(_linear(i/255) for i in range(256))
    gain = 2 ** grade.exposure
    out = Image.new("RGBA", image.size)
    pixels=[]
    for r,g,b,a in image.getdata():
        rgb=[lut[v]*gain*t for v,t in zip((r,g,b),grade.tint)]
        lum=sum(v*w for v,w in zip(rgb,(.2126,.7152,.0722)))
        rgb=[lum+(v-lum)*grade.saturation for v in rgb]
        pixels.append(tuple(round(_srgb(v)*255) for v in rgb)+(a,))
    out.putdata(pixels)
    return out
