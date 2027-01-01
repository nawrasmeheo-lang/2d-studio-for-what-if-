"""Turn an AI-generated layered character package into a ready Rig2D actor."""
from __future__ import annotations

import json
import shutil
from pathlib import Path, PurePosixPath
from typing import Mapping

from PIL import Image

from .character_generation import (OPTIONAL_LAYERS, FACE_FEATURES, FACE_VARIANT_LAYERS, EXPRESSIONS, REQUIRED_LANDMARKS, REQUIRED_LAYERS, VIEWS, validate_generation_manifest)
from .rig_quality import inspect_character_rig

LANDMARKS = REQUIRED_LANDMARKS
PART_BONES = {
    "head": "head", "torso": "torso",
    "upper_arm_left": "left_upper_arm", "forearm_left": "left_lower_arm", "hand_left": "left_hand",
    "upper_arm_right": "right_upper_arm", "forearm_right": "right_lower_arm", "hand_right": "right_hand",
    "thigh_left": "left_upper_leg", "shin_left": "left_lower_leg", "foot_left": "left_foot",
    "thigh_right": "right_upper_leg", "shin_right": "right_lower_leg", "foot_right": "right_foot",
    "eyes": "head", "eyebrows": "head", "mouth": "head", "hair_front": "head",
    "hair_back": "hair_back_1", "hair_side": "hair_side_1",
    "hoodie_strings": "hoodie_string_1", "coat_tail": "coat_tail_1",
    "scarf_tail": "scarf_tail_1", "loose_accessory": "accessory_1",
    **{name: "head" for name in FACE_VARIANT_LAYERS},
}
DEFAULT_DEPTH_ORDER = (
    "thigh_left", "shin_left", "foot_left", "thigh_right", "shin_right", "foot_right",
    "upper_arm_left", "forearm_left", "hand_left", "torso", "head",
    "upper_arm_right", "forearm_right", "hand_right", "eyes", "eyebrows", "mouth", "hair_front",
)


def default_landmarks(width: int, height: int) -> dict[str, tuple[float, float]]:
    cx = width / 2
    return {
        "hip_center": (cx, height*.70), "neck": (cx, height*.25), "head_center": (cx, height*.14),
        "shoulder_left": (cx-width*.105, height*.29), "elbow_left": (cx-width*.19, height*.43),
        "wrist_left": (cx-width*.22, height*.55), "shoulder_right": (cx+width*.105, height*.29),
        "elbow_right": (cx+width*.19, height*.43), "wrist_right": (cx+width*.22, height*.55),
        "hip_left": (cx-width*.055, height*.70), "knee_left": (cx-width*.065, height*.84),
        "ankle_left": (cx-width*.07, height*.97), "hip_right": (cx+width*.055, height*.70),
        "knee_right": (cx+width*.065, height*.84), "ankle_right": (cx+width*.07, height*.97),
    }


def _normalise_landmarks(width: int, height: int, supplied: Mapping | None):
    points = default_landmarks(width, height)
    if supplied is not None:
        if not isinstance(supplied, Mapping):
            raise ValueError("landmarks must be an object")
        missing, extra = set(LANDMARKS)-set(supplied), set(supplied)-set(LANDMARKS)
        if missing:
            raise ValueError("missing landmarks: " + ", ".join(sorted(missing)))
        if extra:
            raise ValueError("unknown landmarks: " + ", ".join(sorted(extra)))
        for name, value in supplied.items():
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                raise ValueError(f"landmark {name} must be [x, y]")
            x, y = float(value[0]), float(value[1])
            if not (0 <= x <= width and 0 <= y <= height):
                raise ValueError(f"landmark {name} is outside the character canvas")
            points[name] = (x, y)
    return points


def build_humanoid_bones(width: int, height: int, landmarks: Mapping | None = None):
    from .core import Bone, Rig, Transform
    p = _normalise_landmarks(width, height, landmarks)

    def local(name, parent, origin, pivot):
        ox, oy = p[origin]
        px, py = p[pivot]
        return {"name": name, "parent": parent, "rest": {"x": px-ox, "y": py-oy}}

    bones = [
        {"name": "root", "parent": None, "rest": {"x": p["hip_center"][0], "y": p["hip_center"][1]}},
        local("torso", "root", "hip_center", "hip_center"),
        local("head", "torso", "hip_center", "neck"),
        local("left_upper_arm", "torso", "hip_center", "shoulder_left"),
        local("left_lower_arm", "left_upper_arm", "shoulder_left", "elbow_left"),
        local("left_hand", "left_lower_arm", "elbow_left", "wrist_left"),
        local("right_upper_arm", "torso", "hip_center", "shoulder_right"),
        local("right_lower_arm", "right_upper_arm", "shoulder_right", "elbow_right"),
        local("right_hand", "right_lower_arm", "elbow_right", "wrist_right"),
        local("left_upper_leg", "root", "hip_center", "hip_left"),
        local("left_lower_leg", "left_upper_leg", "hip_left", "knee_left"),
        local("left_foot", "left_lower_leg", "knee_left", "ankle_left"),
        local("right_upper_leg", "root", "hip_center", "hip_right"),
        local("right_lower_leg", "right_upper_leg", "hip_right", "knee_right"),
        local("right_foot", "right_lower_leg", "knee_right", "ankle_right"),
    ]
    # Optional articulated secondary chains. Their pivots are deliberately
    # attached to head/torso and continue as short, stable child segments.
    secondary_specs = {
        "hair_back": ("head", "hair_back", (0.0, -height * .13), (height * .09, height * .08)),
        "hair_side": ("head", "hair_side", (0.0, -height * .08), (height * .07, height * .07)),
        "hoodie_strings": ("torso", "hoodie_string", (-width * .025, -height * .40), (height * .045, height * .045)),
        "coat_tail": ("torso", "coat_tail", (0.0, height * .18), (height * .12, height * .12)),
        "scarf_tail": ("head", "scarf_tail", (width * .06, height * .04), (height * .09, height * .09)),
        "loose_accessory": ("torso", "accessory", (width * .12, -height * .20), (height * .07, height * .07)),
    }
    for part_name, (parent, prefix, first_offset, segment) in secondary_specs.items():
        first, second = f"{prefix}_1", f"{prefix}_2"
        bones.extend([
            {"name": first, "parent": parent, "rest": {"x": first_offset[0], "y": first_offset[1]}},
            {"name": second, "parent": first, "rest": {"x": segment[0], "y": segment[1]}},
        ])
    Rig([Bone(b["name"], b["parent"], Transform(**b["rest"])) for b in bones])
    return bones


def _safe_package_file(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative.strip() or "\\" in relative or ":" in relative:
        raise ValueError("unsafe package path; use POSIX-style relative paths")
    posix = PurePosixPath(relative)
    if posix.is_absolute() or ".." in posix.parts:
        raise ValueError("unsafe relative path in character package")
    path = (root / Path(*posix.parts)).resolve()
    if not path.is_relative_to(root):
        raise ValueError("package file escapes character package")
    return path


def _depth_values(manifest, layer_names):
    supplied = manifest.get("z_order")
    if supplied is None:
        order = [name for name in DEFAULT_DEPTH_ORDER if name in layer_names]
        order.extend(name for name in layer_names if name not in order)
        depths = {name: index for index, name in enumerate(order)}
        for name in layer_names:
            for expression in EXPRESSIONS:
                for feature in FACE_FEATURES:
                    if name == f"{feature}_{expression}":
                        depths[name] = DEFAULT_DEPTH_ORDER.index(feature)
        return depths
    if not isinstance(supplied, dict):
        raise ValueError("z_order must map layer names to integer depths")
    result = {}
    for name in layer_names:
        default = DEFAULT_DEPTH_ORDER.index(name) if name in DEFAULT_DEPTH_ORDER else 100
        for expression in EXPRESSIONS:
            for feature in FACE_FEATURES:
                if name == f"{feature}_{expression}":
                    default = DEFAULT_DEPTH_ORDER.index(feature)
        value = supplied.get(name, default)
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"z_order for {name} must be an integer")
        result[name] = value
    return result


def import_character_package(package_dir: str | Path, output_path: str | Path,
                             step: int = 6, landmarks: Mapping | None = None) -> Path:
    if not isinstance(step, int) or isinstance(step, bool) or step < 1:
        raise ValueError("mesh step must be a positive integer")
    root = Path(package_dir).resolve()
    manifest_path = root / "character_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"missing {manifest_path.name}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = validate_generation_manifest(manifest)
    if errors:
        raise ValueError("invalid character manifest: " + "; ".join(errors))
    files = manifest["files"]
    for view in VIEWS:
        view_path = _safe_package_file(root, files[f"view:{view}"])
        if not view_path.is_file():
            raise FileNotFoundError(f"missing generated reference view: {view}")
        with Image.open(view_path) as image:
            image.verify()

    layer_names = list(REQUIRED_LAYERS) + [n for n in OPTIONAL_LAYERS + FACE_VARIANT_LAYERS if f"layer:{n}" in files]
    dimensions, source_parts, layer_images = None, [], {}
    for name in layer_names:
        path = _safe_package_file(root, files[f"layer:{name}"])
        if not path.is_file():
            raise FileNotFoundError(f"missing generated layer: {name}")
        with Image.open(path) as source:
            source.load()
            image = source.convert("RGBA")
        if dimensions is None:
            dimensions = image.size
        elif image.size != dimensions:
            raise ValueError(f"layer {name} has size {image.size}; expected {dimensions}")
        if image.getchannel("A").getbbox() is None:
            raise ValueError(f"generated layer {name} is fully transparent")
        layer_images[name] = image
        source_parts.append((name, path))
    width, height = dimensions
    supplied = landmarks if landmarks is not None else manifest.get("landmarks")
    points = _normalise_landmarks(width, height, supplied)
    bones = build_humanoid_bones(width, height, points)
    secondary_specs = {
        "hair_back": ("head", ("hair_back_1", "hair_back_2"), (height*.09, height*.08), (0., 1.), 7.0, .78),
        "hair_side": ("head", ("hair_side_1", "hair_side_2"), (height*.07, height*.07), (1., .2), 9.0, .72),
        "hoodie_strings": ("torso", ("hoodie_string_1", "hoodie_string_2"), (height*.045, height*.045), (0., 1.), 12.0, .62),
        "coat_tail": ("torso", ("coat_tail_1", "coat_tail_2"), (height*.12, height*.12), (0., 1.), 5.0, .88),
        "scarf_tail": ("head", ("scarf_tail_1", "scarf_tail_2"), (height*.09, height*.09), (1., .4), 6.0, .82),
        "loose_accessory": ("torso", ("accessory_1", "accessory_2"), (height*.07, height*.07), (1., .3), 10.0, .68),
    }
    chain_bindings = []
    for part_name, (parent, names, lengths, direction, frequency, damping) in secondary_specs.items():
        if part_name in layer_names:
            chain_bindings.append({"root": parent, "bones": list(names),
                                   "lengths": list(lengths), "direction": list(direction),
                                   "frequency": frequency, "damping": damping})
    quality = inspect_character_rig(points, layer_images, width, height)
    depths = _depth_values(manifest, layer_names)

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    texture_dir = output.parent / "textures"
    texture_dir.mkdir(parents=True, exist_ok=True)
    parts = []
    for name, source in source_parts:
        destination = texture_dir / f"{name}.png"
        if source != destination.resolve():
            shutil.copy2(source, destination)
        part = {"name": name, "texture": f"textures/{name}.png", "z": depths[name],
                "step": step, "bind_bone": PART_BONES[name]}
        for expression in EXPRESSIONS:
            for feature in FACE_FEATURES:
                if name == f"{feature}_{expression}":
                    part["expression"] = expression
                    part["face_feature"] = feature
        if name in FACE_FEATURES:
            part["face_feature"] = name
        parts.append(part)
    character = {
        "version": 1, "character_id": manifest["character_id"],
        "identity": manifest["identity_lock"], "canvas": {"width": width, "height": height},
        "rig_source": "ai_landmarks" if supplied else "proportion_template",
        "landmarks": {name: list(value) for name, value in points.items()},
        "quality_report": quality, "bones": bones, "parts": parts,
        "secondary_motion": {"wind": [0.0, 0.0], "gravity": [0.0, 30.0],
                             "chain_bindings": chain_bindings},
    }
    output.write_text(json.dumps(character, ensure_ascii=False, indent=2), encoding="utf-8")
    return output
