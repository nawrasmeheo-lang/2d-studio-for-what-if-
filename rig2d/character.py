"""Engine-native textured character assembly without external animation software."""
import json
from dataclasses import replace
from pathlib import Path
from PIL import Image, ImageDraw
from .core import Bone, Rig, Transform, Vertex
from .auto_mesh import grid_skin
from .raster import Part, render_scene


class Character:
    def __init__(self, rig, parts, landmarks=None):
        self.rig = rig
        self.parts = tuple(parts)
        self.landmarks = dict(landmarks or {})
        self._viseme_parts = {}
        if self.landmarks:
            self._build_viseme_parts()

    def _build_viseme_parts(self):
        from .viseme_alignment import VISEME_SHAPES
        from .core import Vertex
        from .auto_mesh import grid_skin
        width, height = self.parts[0].texture.size
        head = self.landmarks.get("head_center", (width / 2, height * .14))
        cx, cy = float(head[0]), float(head[1]) + height * .085
        for shape, profile in VISEME_SHAPES.items():
            opening, mouth_width, roundness, teeth, tongue = profile
            image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            mw = max(5, width * .052 * mouth_width)
            mh = max(2, height * (.006 + .030 * opening))
            if opening <= .025:
                draw.line((cx-mw*.28,cy,cx+mw*.28,cy),fill=(35,12,20,255),width=max(1,int(height*.002)))
            elif opening > .025:
                draw.ellipse((cx-mw/2, cy-mh/2, cx+mw/2, cy+mh/2), fill=(35,12,20,255))
                if teeth > .12:
                    th = max(1, mh * min(.45, teeth * .45))
                    draw.rounded_rectangle((cx-mw*.38,cy-mh*.34,cx+mw*.38,cy-mh*.34+th), radius=max(1,th*.3), fill=(245,239,224,255))
                if tongue > .08:
                    tw, th = mw*.34, max(1,mh*.24)
                    draw.ellipse((cx-tw/2,cy+mh*.12,cx+tw/2,cy+mh*.12+th), fill=(185,72,91,255))
            skin = grid_skin(image, self.rig, step=8, threshold=0, limit=1)
            skin.vertices = [Vertex(v.point, (("head", 1.0),)) for v in skin.vertices]
            self._viseme_parts[shape] = Part(image,skin,self.rig,max((part.z for part in self.parts),default=0)+1,True,1.0,"procedural_viseme_"+shape,None,"mouth")

    def _parts_for_expression(self, expression):
        from .character_generation import EXPRESSIONS
        if expression not in EXPRESSIONS:
            raise ValueError("unknown facial expression: " + str(expression))
        variant_features = {
            part.face_feature for part in self.parts
            if part.expression == expression and part.face_feature
        }
        return tuple(
            part for part in self.parts
            if part.expression == expression
            or (part.expression is None and part.face_feature not in variant_features)
        )

    def render(self, pose, size, quality=2, safe=False, expression="neutral", viseme=None):
        parts = list(self._parts_for_expression(expression))
        if isinstance(viseme, tuple):
            if (len(viseme) != 3 or viseme[0] not in self._viseme_parts
                    or viseme[1] not in self._viseme_parts
                    or not isinstance(viseme[2], (int, float))
                    or not 0.0 <= viseme[2] <= 1.0):
                raise ValueError("invalid viseme crossfade")
            first, second, blend = viseme
            parts = [part for part in parts if part.face_feature != "mouth"]
            if blend < 1.0:
                parts.append(replace(self._viseme_parts[first],
                                     opacity=1.0 - float(blend)))
            if blend > 0.0:
                parts.append(replace(self._viseme_parts[second],
                                     opacity=float(blend)))
        elif viseme is not None and viseme in self._viseme_parts:
            parts = [part for part in parts if part.face_feature != "mouth"]
            parts.append(self._viseme_parts[viseme])
        return render_scene(parts, pose, size, quality, safe)

    def render_motion(self, t, size, events=(), cues=(), poses=None, quality=2,
                      safe=True, expression="neutral", face_events=(), phonemes=()):
        from .motion_controller import MotionController
        from .face_animation import sample_expression
        pose = MotionController(self.rig, poses).sample(t, events, cues)
        expression = sample_expression(t, face_events, expression)
        viseme = next((cue.get("shape") for cue in phonemes
                       if cue.get("start", 0) <= t < cue.get("end", 0)), None)
        return self.render(pose, size, quality, safe, expression, viseme)


def load_character(path):
    """Load version 1 JSON with weighted PNG parts and optional rigid bone bindings.

    A part may specify bind_bone to rotate the entire registered layer around
    one anatomical pivot. Parts without it retain automatic multi-bone weights.
    """
    path = Path(path).resolve()
    root = path.parent
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1:
        raise ValueError("unsupported character version")
    bones = []
    for b in data["bones"]:
        rest = b.get("rest", {})
        if set(rest) - {"x", "y", "rotation", "sx", "sy"}:
            raise ValueError("unknown transform property")
        bones.append(Bone(b["name"], b.get("parent"), Transform(**rest)))
    rig = Rig(bones)
    parts = []
    names = set()
    for p in data["parts"]:
        name = p["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("duplicate or invalid part")
        names.add(name)
        target = (root / p["texture"]).resolve()
        if not target.is_relative_to(root):
            raise ValueError("texture escapes character directory")
        with Image.open(target) as source:
            source.load()
            image = source.convert("RGBA")
        step = p.get("step", 8)
        skin = grid_skin(image, rig, step, p.get("threshold", 8), p.get("max_weights", 4))
        bind_bone = p.get("bind_bone")
        if bind_bone is not None:
            if bind_bone not in rig.bones:
                raise ValueError("unknown bind_bone " + str(bind_bone))
            # The full-canvas layer rotates as one part around its anatomical pivot.
            skin.vertices = [
                Vertex(vertex.point, ((bind_bone, 1.0),))
                for vertex in skin.vertices
            ]
        opacity = float(p.get("opacity", 1))
        if not 0 <= opacity <= 1:
            raise ValueError("invalid opacity")
        z = p.get("z", 0)
        if not isinstance(z, int):
            raise ValueError("z must be integer")
        expression = p.get("expression")
        face_feature = p.get("face_feature")
        if expression is not None or face_feature is not None:
            from .character_generation import EXPRESSIONS, FACE_FEATURES
            if face_feature not in FACE_FEATURES:
                raise ValueError("invalid face feature metadata")
            if expression is not None and expression not in EXPRESSIONS:
                raise ValueError("invalid face expression layer metadata")
        parts.append(Part(image, skin, rig, z, p.get("visible", True), opacity,
                          name, expression, face_feature))
    return Character(rig, sorted(parts, key=lambda part: part.z), data.get('landmarks'))
