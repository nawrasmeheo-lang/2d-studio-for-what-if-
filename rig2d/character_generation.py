"""AI-first character design contracts for the 2D studio."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


VIEWS = ("front", "three_quarter", "side", "back")
EXPRESSIONS = ("neutral", "happy", "sad", "angry", "surprised", "scared", "talking")
REQUIRED_LANDMARKS = (
    "hip_center", "neck", "head_center",
    "shoulder_left", "elbow_left", "wrist_left",
    "shoulder_right", "elbow_right", "wrist_right",
    "hip_left", "knee_left", "ankle_left",
    "hip_right", "knee_right", "ankle_right",
)
REQUIRED_LAYERS = (
    "head", "torso", "upper_arm_left", "forearm_left", "hand_left",
    "upper_arm_right", "forearm_right", "hand_right", "thigh_left",
    "shin_left", "foot_left", "thigh_right", "shin_right", "foot_right",
)
OPTIONAL_LAYERS = ("eyes", "eyebrows", "mouth", "hair_front", "hair_back", "hair_side", "hoodie_strings", "coat_tail", "scarf_tail", "loose_accessory")
FACE_FEATURES = ("eyes", "eyebrows", "mouth")
FACE_VARIANT_LAYERS = tuple(f"{feature}_{expression}" for expression in EXPRESSIONS for feature in FACE_FEATURES)

DEFAULT_VISUAL_STYLE_REFERENCE = """VISUAL STYLE REFERENCE — STICKMAN HOODIE HERO
Overall language: premium 2D action-animation character design, clean graphic silhouettes,
confident ink-like outlines, controlled cel shading, crisp readable shapes and polished finish.
Character archetype: expressive minimalist stickman humanoid; large perfectly round or subtly
shaped matte-black head with no nose and no realistic skin; expressive sharp white eye shapes
that can change for emotion; slim black neck and dark simplified hands.
Signature outfit for the baseline hero: oversized white/light-grey hooded sweatshirt with
clear hood volume, folded fabric seams, ribbed cuffs and hem, two drawstrings and subtle
cool lavender-blue shadow planes; loose black cargo/jogger trousers with readable pockets
and folds; chunky white sneakers with layered soles and restrained grey/lavender details.
Body proportions: compact stylized head, narrow athletic torso, long expressive limbs,
clear elbow/knee silhouettes and readable hands/feet; not realistic anatomy and not a
generic featureless stick made only of lines.
Rendering: consistent line weight, strong separation between overlapping limbs, subtle
fabric folds, restrained highlights, soft cool-blue rim light only on presentation sheets.
Production layers themselves stay clean, isolated RGBA with no glow, cast shadow, scenery,
floor, typography, colored rig lines or decorative effects.
Continuity: same head diameter, eye spacing, hoodie construction, trouser cut, shoe design,
limb thickness and palette across all views and poses. Change only story-required traits.
Adapt character-specific costume, colors and accessories from the character brief; preserve
the same graphic stickman animation language. Do not force a white hoodie on characters
whose approved brief specifies a different costume.
""" 


def build_visual_style_reference(style: str | None = None) -> str:
    """Return the supplied character art direction, never force one universal species/style."""
    if isinstance(style, str) and style.strip():
        return (
            "CHARACTER-SPECIFIC ART DIRECTION (highest priority):\n"
            + style.strip()
            + "\nPreserve the reference character's own design language, anatomy, silhouette, "
              "face, costume and proportions. Do not convert it into a stickman or another "
              "unrequested style."
        )
    return DEFAULT_VISUAL_STYLE_REFERENCE.strip()


BONE_HIERARCHY = {
    "root": None,
    "torso": "root",
    "head": "torso",
    "left_upper_arm": "torso",
    "left_lower_arm": "left_upper_arm",
    "left_hand": "left_lower_arm",
    "right_upper_arm": "torso",
    "right_lower_arm": "right_upper_arm",
    "right_hand": "right_lower_arm",
    "left_upper_leg": "root",
    "left_lower_leg": "left_upper_leg",
    "left_foot": "left_lower_leg",
    "right_upper_leg": "root",
    "right_lower_leg": "right_upper_leg",
    "right_foot": "right_lower_leg"
}
LAYER_BINDINGS = {
    "head": "head",
    "torso": "torso",
    "upper_arm_left": "left_upper_arm",
    "forearm_left": "left_lower_arm",
    "hand_left": "left_hand",
    "upper_arm_right": "right_upper_arm",
    "forearm_right": "right_lower_arm",
    "hand_right": "right_hand",
    "thigh_left": "left_upper_leg",
    "shin_left": "left_lower_leg",
    "foot_left": "left_foot",
    "thigh_right": "right_upper_leg",
    "shin_right": "right_lower_leg",
    "foot_right": "right_foot"
}
LAYER_LANDMARK_PAIRS = {
    "head": [
        "neck",
        "head_center"
    ],
    "torso": [
        "hip_center",
        "neck"
    ],
    "upper_arm_left": [
        "shoulder_left",
        "elbow_left"
    ],
    "forearm_left": [
        "elbow_left",
        "wrist_left"
    ],
    "hand_left": [
        "wrist_left",
        "wrist_left"
    ],
    "upper_arm_right": [
        "shoulder_right",
        "elbow_right"
    ],
    "forearm_right": [
        "elbow_right",
        "wrist_right"
    ],
    "hand_right": [
        "wrist_right",
        "wrist_right"
    ],
    "thigh_left": [
        "hip_left",
        "knee_left"
    ],
    "shin_left": [
        "knee_left",
        "ankle_left"
    ],
    "foot_left": [
        "ankle_left",
        "ankle_left"
    ],
    "thigh_right": [
        "hip_right",
        "knee_right"
    ],
    "shin_right": [
        "knee_right",
        "ankle_right"
    ],
    "foot_right": [
        "ankle_right",
        "ankle_right"
    ]
}
LANDMARK_MEANINGS = {
    "hip_center": "pelvis/root pivot, centered between the hips",
    "neck": "neck pivot at the base of the skull",
    "head_center": "visual center of the head, not a rotation pivot",
    "shoulder_left": "left shoulder joint",
    "elbow_left": "left elbow hinge",
    "wrist_left": "left wrist hinge",
    "shoulder_right": "right shoulder joint",
    "elbow_right": "right elbow hinge",
    "wrist_right": "right wrist hinge",
    "hip_left": "left hip joint",
    "knee_left": "left knee hinge",
    "ankle_left": "left ankle hinge",
    "hip_right": "right hip joint",
    "knee_right": "right knee hinge",
    "ankle_right": "right ankle hinge",
}


def build_rig_reference_prompt(canvas: tuple[int, int] = (1024, 1024),
                              visual_style: str | None = None) -> str:
    """Reusable visual/structural contract for images and text-based character generation."""
    lines = [
        "RIG2D CHARACTER GENERATION CONTRACT — VERSION 1",
        "Generate a front-facing, animation-ready 2D character that fits the exact skeleton below.",
        "This is a structural and visual asset contract, not merely an illustration prompt.",
        "VISUAL STYLE REFERENCE:",
        build_visual_style_reference(visual_style),
        f"COORDINATE SYSTEM: shared {canvas[0]}x{canvas[1]} transparent RGBA canvas; x increases right, y increases down.",
        "Use the character's own anatomical proportions, but all part images must share identical canvas registration.",
        "BONE HIERARCHY (child -> parent):",
    ]
    lines.extend(f"- {bone}: " + (parent if parent else "ROOT") for bone, parent in BONE_HIERARCHY.items())
    lines.append("LAYER -> bind_bone -> start/end landmarks:")
    for layer, bone in LAYER_BINDINGS.items():
        start, end = LAYER_LANDMARK_PAIRS[layer]
        lines.append(f"- {layer} -> {bone} -> {start} to {end}")
    lines.append("LANDMARK DEFINITIONS:")
    lines.extend(f"- {name}: {meaning}" for name, meaning in LANDMARK_MEANINGS.items())
    lines.extend([
        "ANATOMICAL RULES:",
        "- Left and right always mean the character's own anatomical left and right, not viewer left/right.",
        "- Arms connect shoulder -> elbow -> wrist; legs connect hip -> knee -> ankle.",
        "- Put each joint pivot exactly at the center of its hinge and preserve hidden overlap pixels beyond both ends.",
        "- Do not fuse adjacent limbs; do not crop hands, shoes, head, or clothing.",
        "- Torso includes pelvis; head is a separate piece; shoes/feet remain separate pieces.",
        "- Every layer must be isolated, non-empty, transparent outside its silhouette, and aligned to the same canvas.",
        "- Keep front/three-quarter/side/back views and expression variations on-model with identical proportions and costume.",
        "- Never draw bone lines, colored rig guides, labels, arrows, text, watermarks, or a checkerboard into production character layers.",
        "- Return the exact layer names and bone names above; do not rename, translate, or invent joints.",
        "REQUIRED OUTPUT: four model views, separate transparent body-part PNGs, facial feature overlays, and normalized landmark coordinates.",
        "If the image model cannot provide exact landmark JSON, do not guess silently: mark landmarks as needing calibration and retain the default template for importer validation.",
    ])
    return "\n".join(lines)


def rig_reference_schema(canvas: tuple[int, int] = (1024, 1024)) -> dict:
    return {
        "version": 1,
        "canvas": {"width": canvas[0], "height": canvas[1], "format": "PNG RGBA"},
        "bone_hierarchy": BONE_HIERARCHY,
        "layer_bindings": LAYER_BINDINGS,
        "layer_landmark_pairs": LAYER_LANDMARK_PAIRS,
        "landmark_meanings": LANDMARK_MEANINGS,
        "required_landmarks": list(REQUIRED_LANDMARKS),
        "required_layers": list(REQUIRED_LAYERS),
        "expressions": list(EXPRESSIONS),
        "views": list(VIEWS),
    }



@dataclass(frozen=True)
class CharacterBrief:
    """User-authored identity constraints for one AI-generated character."""
    name: str
    description: str
    visual_style: str = "polished 2D animation, clean readable silhouettes"
    age_range: str = "unspecified adult"
    body_type: str = "as described"
    costume: str = "as described"
    palette: tuple[str, ...] = ()
    distinguishing_features: tuple[str, ...] = ()
    avoid: tuple[str, ...] = ()
    canvas: tuple[int, int] = (2048, 2048)

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("character name is required")
        if not self.description.strip():
            raise ValueError("character description is required")
        if len(self.canvas) != 2 or any(
            not isinstance(v, int) or v < 256 or v > 8192 for v in self.canvas
        ):
            raise ValueError("canvas dimensions must be integers from 256 to 8192")


def _bullet(values: tuple[str, ...]) -> str:
    return "\n".join(f"- {value}" for value in values) if values else "- No extra constraints"


def build_character_prompt(brief: CharacterBrief) -> str:
    """Create a detailed prompt emphasizing identity consistency and editability."""
    return f"""Create an original 2D animation character design package.

CHARACTER IDENTITY (must remain invariant in every output):
Name: {brief.name}
Description: {brief.description}
Age range: {brief.age_range}
Body type: {brief.body_type}
Costume: {brief.costume}
Visual style: {brief.visual_style}

Distinctive features (never omit or redesign):
{_bullet(brief.distinguishing_features)}

Approved color palette:
{_bullet(brief.palette)}

Things to avoid:
{_bullet(brief.avoid)}

OUTPUT A — MODEL SHEET:
One clean, orthographic character sheet with front, three-quarter, side,
and back views. Keep head/body proportions, facial identity, costume,
accessories, markings, and colors exactly consistent across views.
Neutral relaxed standing pose, arms slightly separated from torso,
feet visible, no perspective distortion, no props obscuring the body.
No labels, typography, watermark, extra characters, or background scenery.

OUTPUT B — EXPRESSION SHEET:
The same exact character and camera scale, showing these expressions:
{", ".join(EXPRESSIONS)}. Change facial expression only; do not change
head shape, eye spacing, hairstyle, costume, or proportions.

OUTPUT C — ANIMATION SOURCE PARTS:
Create separate RGBA transparent PNG layers, all registered to the same
canvas of {brief.canvas[0]}x{brief.canvas[1]} pixels and the same character
coordinate system. Required parts: {", ".join(REQUIRED_LAYERS)}.
When possible, also deliver separate optional face layers and secondary-motion cloth/hair/accessory layers: {", ".join(OPTIONAL_LAYERS)}
For facial animation, deliver eyes, eyebrows and mouth as separate RGBA
transparent layers for EVERY expression, named: {", ".join(FACE_VARIANT_LAYERS)}.
Each variant must align exactly to the same canvas and head landmarks.
Parts must have clean edges, sensible overlap at joints, and hidden overlap
pixels under joints to prevent gaps during rotation. Do not bake shadows,
background, or a floor into character layers.

RIG2D BONE AND LAYER BINDING CONTRACT:\n{build_rig_reference_prompt(brief.canvas, brief.visual_style)}\n\nOUTPUT D — JOINT LANDMARK DATA:
Return a machine-readable "landmarks" object in character_manifest.json.
Coordinates are pixel [x, y] positions on the shared front-view canvas.
Include exactly these anatomical pivots: {", ".join(REQUIRED_LANDMARKS)}.
Place each point at the actual joint center, not at the middle of a limb.
These coordinates will become the rotation pivots of the 2D skeleton.

IMPORTANT:
A flattened model sheet is reference material, not a rig-ready character.
Do not claim layers are separated unless each part is delivered as its own
transparent image file. Preserve a stable character identity key across
all views, expressions, and future shots.
"""


def build_generation_request(brief: CharacterBrief, character_id: str) -> dict[str, Any]:
    """Provider-neutral request envelope; adapters map it to their own API."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,63}", character_id):
        raise ValueError("character_id must be 2-64 safe characters")
    return {
        "schema_version": 1,
        "task": "generate_2d_character_package",
        "character_id": character_id,
        "identity_lock": {
            "name": brief.name,
            "description": brief.description,
            "palette": list(brief.palette),
            "distinguishing_features": list(brief.distinguishing_features),
        },
        "canvas": {"width": brief.canvas[0], "height": brief.canvas[1], "format": "png", "color": "RGBA"},
        "required_views": list(VIEWS),
        "required_expressions": list(EXPRESSIONS),
        "required_landmarks": list(REQUIRED_LANDMARKS),
        "required_layers": list(REQUIRED_LAYERS),
        "rig_schema": rig_reference_schema(brief.canvas),
        "optional_layers": list(OPTIONAL_LAYERS),
        "face_variant_layers": list(FACE_VARIANT_LAYERS),
        "prompt": build_character_prompt(brief),
        "deliverables": {
            "model_sheet": "references/model_sheet.png",
            "expression_sheet": "references/expressions.png",
            "views": {view: f"references/views/{view}.png" for view in VIEWS},
            "layers": {name: f"layers/{name}.png" for name in REQUIRED_LAYERS},
            "optional_layers": {name: f"layers/{name}.png" for name in OPTIONAL_LAYERS},
            "face_variant_layers": {name: f"layers/{name}.png" for name in FACE_VARIANT_LAYERS},
        },
        "notes": [
            "Reference images do not replace separate transparent layer files.",
            "All views must depict the same character identity.",
            "Joint landmarks must be measured on the shared front-view canvas.",
            "Optional face layers are separate transparent overlays bound to the head.",
            "Hair back/side, hoodie strings, coat tails, scarf tails and loose accessories must be separate transparent layers when present; never merge them into torso or head.",
            "Secondary-motion parts must include overlap at their attachment point and be aligned to the same canvas.",
            "Keep the original generated references for visual quality review.",
        ],
    }


def validate_generation_manifest(data: dict[str, Any]) -> list[str]:
    """Return actionable validation errors for an AI/provider manifest."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not isinstance(data.get("character_id"), str) or not data["character_id"].strip():
        errors.append("character_id is required")
    identity = data.get("identity_lock")
    if not isinstance(identity, dict) or not identity.get("name") or not identity.get("description"):
        errors.append("identity_lock must include name and description")
    files = data.get("files")
    if not isinstance(files, dict):
        errors.append("files must be an object mapping deliverable names to relative paths")
        return errors
    required = [f"view:{name}" for name in VIEWS] + [f"layer:{name}" for name in REQUIRED_LAYERS]
    for key in required:
        value = files.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing file entry: {key}")
            continue
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            errors.append(f"unsafe relative path for {key}")
    for name in OPTIONAL_LAYERS + FACE_VARIANT_LAYERS:
        key = f"layer:{name}"
        value = files.get(key)
        if value is not None:
            path = Path(value) if isinstance(value, str) else None
            if path is None or path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
                errors.append(f"unsafe optional layer path for {key}")
    return errors


def write_generation_request(brief: CharacterBrief, character_id: str, output_dir: str | Path) -> Path:
    """Write the request JSON and prompt text for a provider adapter or manual handoff."""
    target = Path(output_dir).resolve()
    target.mkdir(parents=True, exist_ok=True)
    request = build_generation_request(brief, character_id)
    request_path = target / "generation_request.json"
    request_path.write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding="utf-8")
    (target / "generation_prompt.txt").write_text(request["prompt"], encoding="utf-8")
    (target / "rig_reference_prompt.txt").write_text(build_rig_reference_prompt(brief.canvas), encoding="utf-8")
    (target / "rig_schema.json").write_text(json.dumps(rig_reference_schema(brief.canvas), ensure_ascii=False, indent=2), encoding="utf-8")
    (target / "visual_style_reference.txt").write_text(build_visual_style_reference(), encoding="utf-8")
    return request_path
