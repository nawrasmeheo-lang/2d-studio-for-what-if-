"""Sequential deterministic performance playback with explicit secondary state."""
from dataclasses import dataclass, replace
from copy import deepcopy
from bisect import bisect_right
from math import isfinite
from .motion_controller import MotionController
from .secondary import Spring,lock_foot,FootLock
from .render_cache import RenderCache
from .secondary_rig import SecondaryRig
from .contact_rig import ContactRig,gait_contacts
from .actor_ik import sample_ik_targets, bone_attachment


def _sample_viseme(time, cues, starts=None, blend_window=0.04):
    """Sample a viseme and softly blend adjacent poses without bridging pauses."""
    if not cues:
        return None
    starts = starts if starts is not None else tuple(
        cue.get("start", 0.0) for cue in cues
    )
    index = bisect_right(starts, time) - 1

    # Check the boundary on either side of the insertion point so the
    # crossfade remains continuous both before and after the next cue starts.
    for left_index in (index - 1, index):
        if not 0 <= left_index < len(cues) - 1:
            continue
        previous, following = cues[left_index:left_index + 2]
        first_shape, second_shape = previous.get("shape"), following.get("shape")
        gap = float(following.get("start", 0.0)) - float(previous.get("end", 0.0))
        if (first_shape != second_shape and 0.0 <= gap <= blend_window
                and first_shape and second_shape):
            boundary = (float(previous["end"]) + float(following["start"])) / 2.0
            half = blend_window / 2.0
            if boundary - half <= time <= boundary + half:
                amount = (time - (boundary - half)) / blend_window
                return (first_shape, second_shape, max(0.0, min(1.0, amount)))

    if 0 <= index < len(cues):
        current = cues[index]
        if current.get("start", 0.0) <= time < current.get("end", 0.0):
            return current.get("shape")
    return None

@dataclass
class PlaybackState:
    time:float=0.
    angular:dict=None
    feet:dict=None
    chains:dict=None
    def __post_init__(self):
        if self.angular is None:self.angular={}
        if self.feet is None:self.feet={}
        if self.chains is None:self.chains={}

class PerformancePlayer:
    def __init__(self,character,events=(),cues=(),poses=None,secondary_bones=("torso","head"),chain_bindings=(),wind=(0.,0.),gravity=(0.,30.),leg_bindings=(),face_events=(),phonemes=(),ik_events=(),attachment_points=None):
        self.character=character
        self.events=tuple(events);self.cues=tuple(cues);self.face_events=tuple(face_events)
        self.phonemes=tuple(sorted(phonemes, key=lambda cue: cue.get("start", 0.0)))
        self._phoneme_starts=tuple(cue.get("start", 0.0) for cue in self.phonemes)
        self.ik_events=tuple(ik_events);self.attachment_points=dict(attachment_points or {})
        self._last_pose=None
        self._ik_world_transform=None
        self.controller=MotionController(character.rig,poses)
        self.secondary_bones=tuple(secondary_bones)
        self.secondary_rig=SecondaryRig(character.rig,chain_bindings)
        self.contact_rig=ContactRig(character.rig,leg_bindings)
        self.wind=wind;self.gravity=gravity
        self.state=PlaybackState()
        self._tick_state=PlaybackState();self._tick_index=0
        self.cache=RenderCache()
    def reset(self):
        self.state=PlaybackState();self._tick_state=PlaybackState();self._tick_index=0
        self._last_pose=None
    def set_ik_world_transform(self, position, anchor=None, scale=None):
        if callable(position) and anchor is None and scale is None:
            self._ik_world_transform=position
            return
        if (anchor is None or scale is None or len(position) != 2 or len(anchor) != 2
                or not isfinite(scale) or scale <= 0
                or not all(isfinite(v) for v in (*position, *anchor))):
            raise ValueError("invalid actor-to-world IK transform")
        self._ik_world_transform=(tuple(position),tuple(anchor),float(scale))
    def seek(self,t,fps=60):
        if not isfinite(t) or t<0 or not 1<=fps<=240:raise ValueError("invalid seek")
        self.reset()
        return self.advance(t)
    def advance(self,t):
        if not isfinite(t) or t<self.state.time:raise ValueError("time must be monotonic")
        # Canonical 60 Hz state is never modified by fractional preview samples.
        # Thus 24/30/60 FPS and arbitrary intermediate calls share identical history.
        target=int(t*60+1e-9)
        self.state=deepcopy(self._tick_state)
        while self._tick_index<target:
            self._tick_index+=1
            pose=self._step(self._tick_index/60)
        self._tick_state=deepcopy(self.state)
        if t>self.state.time+1e-12:return self._step(t)
        return self._step(t)
    def _step(self,t):
        pose=self.controller.sample(t,self.events,self.cues)
        dt=t-self.state.time
        if not self.state.angular:
            self.state.angular={n:Spring((pose[n].rotation,0.)) for n in self.secondary_bones if n in pose}
        pose,angular=self.controller.secondary_pose(pose,self.state.angular,dt,self.secondary_bones)
        pose,feet=self.contact_rig.step(pose,self.state.feet,gait_contacts(t,self.events))
        pose,chains=self.secondary_rig.step(pose,self.state.chains,dt,self.wind,self.gravity)
        if self.ik_events:
            events=self.ik_events
            if any(event.space == "world" for event in events):
                if self._ik_world_transform is None:
                    raise ValueError("world-space IK events require an actor placement")
                transform=self._ik_world_transform(t) if callable(self._ik_world_transform) else self._ik_world_transform
                if hasattr(transform, "position") and hasattr(transform, "anchor"):
                    position,anchor,scale=transform.position,transform.anchor,transform.scale
                else:
                    position,anchor,scale=transform
                def local(point):
                    return (anchor[0]+(point[0]-position[0])/scale,
                            anchor[1]+(point[1]-position[1])/scale)
                events=tuple(replace(
                    event, target=local(event.target),
                    target_end=local(event.target_end) if event.target_end is not None else None,
                    space="rig",
                ) if event.space == "world" else event for event in events)
            pose,_=sample_ik_targets(self.character.rig,pose,events,t)
        self.state.angular=angular;self.state.chains=chains;self.state.feet=feet;self.state.time=t
        self._last_pose=pose
        return pose
    def attachment_positions(self):
        """Return named world-space attachment points from the most recently sampled pose."""
        if self._last_pose is None:
            return {}
        return {
            name: bone_attachment(self.character.rig, self._last_pose, bone, offset)
            for name, (bone, offset) in self.attachment_points.items()
        }
    def frame(self,t,size,quality=2,safe=True):
        from .face_animation import sample_expression
        expression = sample_expression(t, self.face_events)
        if hasattr(self.character, "_parts_for_expression"):
            parts = self.character._parts_for_expression(expression)
        else:
            parts = self.character.parts
        pose = self.advance(t)
        viseme = _sample_viseme(t, self.phonemes, self._phoneme_starts)
        if viseme is not None and hasattr(self.character, "_viseme_parts"):
            return self.character.render(pose, size, quality, safe, expression, viseme)
        return self.cache.scene(parts,pose,size,quality,safe)
    def frames(self,duration,fps,size,quality=2,safe=True):
        if not isfinite(duration) or duration<=0 or not 1<=fps<=240:raise ValueError("invalid playback settings")
        self.reset()
        for i in range(int(duration*fps)):
            t=i/fps
            yield self.frame(t,size,quality,safe)
