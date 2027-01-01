"""Compose deterministic body, face, phoneme and IK tracks for one actor."""
from dataclasses import dataclass
from math import isfinite
from bisect import bisect_right
from .face_animation import sample_expression
from .viseme_alignment import VISEME_SHAPES
from .actor_ik import sample_ik_targets, bone_attachment


@dataclass(frozen=True)
class PerformanceSample:
    pose: dict
    expression: str
    viseme: str
    mouth_profile: tuple
    attachments: dict
    ik_results: tuple


def sample_performance(rig, motion_controller, time, *, motion_events=(),
                       face_events=(), phonemes=(), ik_events=(),
                       default_expression="neutral", attachment_points=None):
    """Sample all actor performance channels without playback-order state."""
    if not isfinite(time) or time < 0:
        raise ValueError("invalid performance sample time")
    pose = motion_controller.sample(time, motion_events)
    expression = sample_expression(time, face_events, default_expression)
    cues = sorted(phonemes, key=lambda cue: cue["start"])
    index = bisect_right([cue["start"] for cue in cues], time)-1
    viseme = "SIL"
    if index >= 0 and cues[index]["start"] <= time < cues[index]["end"]:
        viseme = cues[index]["shape"]
    if viseme not in VISEME_SHAPES:
        raise ValueError("unknown viseme shape: " + str(viseme))
    pose, ik_results = sample_ik_targets(rig, pose, ik_events, time)
    attachments = {
        name: bone_attachment(rig, pose, bone, offset)
        for name, (bone, offset) in (attachment_points or {}).items()
    }
    return PerformanceSample(pose, expression, viseme,
                             VISEME_SHAPES[viseme], attachments, ik_results)
