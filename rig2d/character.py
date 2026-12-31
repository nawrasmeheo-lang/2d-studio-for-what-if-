"""Engine-native textured character assembly without external animation software."""
import json
from pathlib import Path
from PIL import Image
from .core import Bone, Rig, Transform, Vertex
from .auto_mesh import grid_skin
from .raster import Part, render_scene


class Character:
    def __init__(self, rig, parts):
        self.rig = rig
        self.parts = tuple(parts)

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

    def render(self, pose, size, quality=2, safe=False, expression="neutral"):
        return render_scene(self._parts_for_expression(expression), pose, size, quality, safe)

    def render_motion(self, t, size, events=(), cues=(), poses=None, quality=2,
                      safe=True, expression="neutral", face_events=()):
        from .motion_controller import MotionController
        from .face_animation import sample_expression
        pose = MotionController(self.rig, poses).sample(t, events, cues)
        expression = sample_expression(t, face_events, expression)
        return self.render(pose, size, quality, safe, expression)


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
        if (expression is None) != (face_feature is None):
            raise ValueError("expression and face_feature must be supplied together")
        if expression is not None:
            from .character_generation import EXPRESSIONS, FACE_FEATURES
            if expression not in EXPRESSIONS or face_feature not in FACE_FEATURES:
                raise ValueError("invalid face expression layer metadata")
        parts.append(Part(image, skin, rig, z, p.get("visible", True), opacity,
                          name, expression, face_feature))
    return Character(rig, sorted(parts, key=lambda part: part.z))
