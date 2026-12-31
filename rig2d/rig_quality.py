"""Static quality checks for generated 2D character rigs."""
from __future__ import annotations

from math import hypot


JOINT_LAYER_PAIRS = {
    "shoulder_left": ("torso", "upper_arm_left"),
    "elbow_left": ("upper_arm_left", "forearm_left"),
    "wrist_left": ("forearm_left", "hand_left"),
    "shoulder_right": ("torso", "upper_arm_right"),
    "elbow_right": ("upper_arm_right", "forearm_right"),
    "wrist_right": ("forearm_right", "hand_right"),
    "hip_left": ("torso", "thigh_left"),
    "knee_left": ("thigh_left", "shin_left"),
    "ankle_left": ("shin_left", "foot_left"),
    "hip_right": ("torso", "thigh_right"),
    "knee_right": ("thigh_right", "shin_right"),
    "ankle_right": ("shin_right", "foot_right"),
}


def inspect_character_rig(landmarks, layer_images, width: int, height: int) -> dict:
    """Report collapsed segments and likely alpha gaps at articulation pivots.

    Warnings are advisory: stylised/non-human anatomy can intentionally depart
    from the default humanoid expectations.
    """
    radius = max(3, round(min(width, height) * 0.025))
    min_length = max(2.0, min(width, height) * 0.01)
    segments = (
        ("neck", "head_center", "head/neck"),
        ("shoulder_left", "elbow_left", "left upper arm"),
        ("elbow_left", "wrist_left", "left forearm"),
        ("shoulder_right", "elbow_right", "right upper arm"),
        ("elbow_right", "wrist_right", "right forearm"),
        ("hip_left", "knee_left", "left thigh"),
        ("knee_left", "ankle_left", "left shin"),
        ("hip_right", "knee_right", "right thigh"),
        ("knee_right", "ankle_right", "right shin"),
    )
    warnings = []
    measurements = {}
    for start, end, label in segments:
        a, b = landmarks[start], landmarks[end]
        length = hypot(b[0] - a[0], b[1] - a[1])
        measurements[label] = round(length, 2)
        if length < min_length:
            warnings.append(f"{label} segment is unusually short ({length:.1f}px)")

    joint_checks = {}
    for joint, layer_names in JOINT_LAYER_PAIRS.items():
        x, y = landmarks[joint]
        bounds = (
            max(0, round(x) - radius), max(0, round(y) - radius),
            min(width, round(x) + radius + 1), min(height, round(y) + radius + 1),
        )
        coverage = {}
        for layer_name in layer_names:
            image = layer_images[layer_name]
            crop = image.getchannel("A").crop(bounds)
            coverage[layer_name] = crop.getbbox() is not None
        passed = all(coverage.values())
        joint_checks[joint] = {"layers": coverage, "overlap_near_pivot": passed}
        if not passed:
            missing = ", ".join(name for name, present in coverage.items() if not present)
            warnings.append(f"{joint} may show a seam; no alpha near pivot in: {missing}")

    return {
        "status": "review_required" if warnings else "checks_passed",
        "warnings": warnings,
        "segment_lengths_px": measurements,
        "joint_checks": joint_checks,
        "joint_probe_radius_px": radius,
        "note": "Static alpha checks cannot replace visual review of generated poses.",
    }
