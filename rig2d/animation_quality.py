"""Deterministic structural QA for sampled 2D animation poses."""
from collections.abc import Mapping
from math import hypot, isfinite

from .core import Transform
from .secondary import FootLock


def analyze_pose_sequence(rig, frames, fps=24, max_foot_slide=10.0,
                          max_bone_length_error=0.05):
    """Analyze ordered pose samples and return a JSON-serializable QA report.

    Foot speed is measured from world-space foot positions between consecutive
    samples where that foot is planted in both frames. Bone-length drift is the
    largest relative change in a bone transform's local X/Y scale from rest.
    """
    settings = (fps, max_foot_slide, max_bone_length_error)
    if (any(isinstance(value, bool) or not isinstance(value, (int, float))
            or not isfinite(value) for value in settings) or fps <= 0
            or max_foot_slide < 0 or max_bone_length_error < 0):
        raise ValueError("invalid animation quality settings")
    try:
        samples = tuple(frames)
    except TypeError:
        raise ValueError("frames must be iterable") from None

    foot_names = {name for name in ("left_foot", "right_foot") if name in rig.bones}
    previous_time = None
    previous_world = None
    previous_contacts = {}
    max_foot_speed = 0.0
    max_scale_error = 0.0
    issues = []

    for index, frame in enumerate(samples):
        if not isinstance(frame, Mapping):
            raise ValueError("frame samples must be mappings")
        time = frame.get("time")
        pose = frame.get("pose", {})
        contacts = frame.get("contacts", {})
        if (isinstance(time, bool) or not isinstance(time, (int, float))
                or not isfinite(time) or time < 0):
            raise ValueError("frame time must be finite and non-negative")
        if previous_time is not None and time <= previous_time:
            raise ValueError("frame times must be strictly increasing")
        if not isinstance(pose, Mapping) or not isinstance(contacts, Mapping):
            raise ValueError("pose and contacts must be mappings")
        if set(contacts) - foot_names:
            raise ValueError("contacts contain unknown foot bones")
        if any(not isinstance(value, FootLock) for value in contacts.values()):
            raise ValueError("contacts must contain FootLock values")

        for name, transform in pose.items():
            if name not in rig.bones:
                raise ValueError("pose contains unknown bone: " + str(name))
            if not isinstance(transform, Transform):
                raise ValueError("pose values must be Transform instances")
            values = (transform.x, transform.y, transform.rotation, transform.sx, transform.sy)
            if any(isinstance(value, bool) or not isinstance(value, (int, float))
                   or not isfinite(value) for value in values):
                raise ValueError("pose transforms must contain finite values")
            rest = rig.bones[name].rest
            scale_error = max(
                abs(transform.sx - rest.sx) / max(abs(rest.sx), 1e-9),
                abs(transform.sy - rest.sy) / max(abs(rest.sy), 1e-9),
            )
            max_scale_error = max(max_scale_error, scale_error)

        world = rig.world(pose)
        if previous_time is not None:
            dt = time - previous_time
            for name, contact in contacts.items():
                old_contact = previous_contacts.get(name)
                if contact.planted and old_contact is not None and old_contact.planted:
                    old_point = (previous_world[name][2], previous_world[name][5])
                    new_point = (world[name][2], world[name][5])
                    speed = hypot(new_point[0] - old_point[0],
                                  new_point[1] - old_point[1]) / dt
                    max_foot_speed = max(max_foot_speed, speed)
        previous_time = time
        previous_world = world
        previous_contacts = dict(contacts)

    if max_foot_speed > max_foot_slide:
        issues.append({
            "code": "foot_slide", "severity": "error",
            "value": max_foot_speed, "limit": max_foot_slide,
            "message": "A planted foot moves faster than the configured limit.",
        })
    if max_scale_error > max_bone_length_error:
        issues.append({
            "code": "bone_length_drift", "severity": "error",
            "value": max_scale_error, "limit": max_bone_length_error,
            "message": "A bone's local scale differs from its rest scale.",
        })

    return {
        "ok": not issues,
        "frame_count": len(samples),
        "fps": float(fps),
        "metrics": {
            "max_planted_foot_speed": max_foot_speed,
            "max_bone_length_error": max_scale_error,
        },
        "issues": issues,
    }
