"""Reference-driven procedural 2D performance for the 15-bone humanoid rig."""
from dataclasses import dataclass
from collections.abc import Mapping
from math import sin, cos, pi, isfinite
from .core import Transform
from .pose_library import combine, breathing
from .secondary import Spring, spring_step, FootLock, lock_foot
from .easing import apply_easing

MOTION_NAMES = {
    "idle", "walk", "run", "jump", "attack", "hurt", "fall", "get_up",
    "dodge", "block", "sit", "talk", "point", "celebrate", "cry",
    "sneak", "land", "wave", "look_around",
}


@dataclass(frozen=True)
class MotionEvent:
    start: float
    end: float
    name: str
    strength: float = 1.
    travel: float = 0.
    fade_in: float = 0.12
    fade_out: float = 0.12
    fade_curve: str = "smootherstep"

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.start, self.end, self.strength, self.travel,
                                         self.fade_in, self.fade_out)):
            raise ValueError("invalid event")
        if (self.start < 0 or self.end <= self.start or not 0 <= self.strength <= 1
                or self.fade_in < 0 or self.fade_out < 0):
            raise ValueError("invalid event")
        from .easing import apply_easing
        try:
            apply_easing(0.5, self.fade_curve)
        except ValueError:
            raise ValueError("invalid fade curve") from None
        if self.name not in MOTION_NAMES:
            raise ValueError("unknown motion " + str(self.name))
        if self.travel and self.name not in ("walk", "run"):
            raise ValueError("travel requires walk or run")

    def displacement(self, t):
        u = max(0., min(1., (t-self.start)/(self.end-self.start)))
        return self.travel*self.strength*(u-sin(2*pi*u)/(2*pi))

    def weight(self, t):
        """Return a smooth hold envelope, with independent attack and release."""
        if not self.start <= t < self.end:
            return 0.
        fade_in = 1. if self.fade_in == 0 else apply_easing(
            (t - self.start) / self.fade_in, self.fade_curve
        )
        fade_out = 1. if self.fade_out == 0 else apply_easing(
            (self.end - t) / self.fade_out, self.fade_curve
        )
        # Multiplication keeps the overlap region smooth. A hard minimum has
        # a visible slope corner where attack and release envelopes cross.
        return self.strength * fade_in * fade_out


class MotionController:
    """Mix locomotion, acting beats and secondary performance channels."""
    def __init__(self, rig, poses=None):
        self.rig = rig
        self.poses = poses or {}

    def secondary_pose(self, pose, state, dt, bones=("torso", "head"),
                       frequency=12., damping=.8):
        out = dict(pose)
        next_state = dict(state)
        for name in bones:
            if name not in pose:
                continue
            p = pose[name]
            old = state.get(name, Spring((p.rotation, 0.)))
            target = old.position[0] + (p.rotation-old.position[0]+pi)%(2*pi)-pi
            spring = spring_step(old, (target, 0.), dt, frequency, damping)
            next_state[name] = spring
            out[name] = Transform(p.x, p.y, spring.position[0], p.sx, p.sy)
        return out, next_state

    def sample_with_contacts(self, t, events=(), cues=(), contact_state=None,
                             ground_y=0.):
        """Sample a pose and apply deterministic world-space foot planting.

        Feed the returned contact state into the next chronological sample to
        preserve planted anchors. Omitting it gives a deterministic fresh sample.
        """
        if not isfinite(ground_y):
            raise ValueError("invalid ground height")
        events = tuple(events)
        cues = tuple(cues)
        pose = self.sample(t, events, cues)
        if contact_state is not None and not isinstance(contact_state, Mapping):
            raise TypeError("contact_state must be a mapping of foot names to FootLock values")
        state = dict(contact_state or {})
        foot_names = {name for name in ("left_foot", "right_foot") if name in self.rig.bones}
        if set(state) - foot_names:
            raise ValueError("contact state contains unknown foot bones")
        if any(not isinstance(value, FootLock) for value in state.values()):
            raise ValueError("contact state values must be FootLock instances")
        contacts = {}
        channels = {}
        for event in events:
            if event.name in ("walk", "run"):
                channels[event.name] = max(channels.get(event.name, 0.), event.weight(t))
        locomotion = max(channels.values(), default=0.)
        if locomotion <= 0.:
            return pose, {name: FootLock() for name in ("left_foot", "right_foot")
                          if name in self.rig.bones}

        world = self.rig.world(pose)
        root_name = next((name for name in self.rig.order
                          if self.rig.bones[name].parent is None), None)
        if root_name is None:
            return pose, {}
        active_starts = [event.start for event in events
                         if event.name in ("walk", "run") and event.weight(t) > 0.]
        elapsed = t - max(active_starts, default=0.)
        phase = 2. * pi * elapsed * (1.5 + 1.2 * channels.get("run", 0.))
        corrections = []
        for name, offset in (("left_foot", 0.), ("right_foot", pi)):
            if name not in self.rig.bones:
                continue
            matrix = world[name]
            foot = (matrix[2], matrix[5])
            stride = cos(phase + offset)
            confidence = locomotion * apply_easing(
                max(0., min(1., (stride + .12) / .24)), "smoothstep"
            )
            previous = state.get(name, FootLock())
            next_contact, anchor = lock_foot(previous, (foot[0], ground_y), confidence)
            contacts[name] = next_contact
            if next_contact.planted:
                corrections.append((anchor[0] - foot[0], anchor[1] - foot[1]))
        if corrections:
            dx = sum(value[0] for value in corrections) / len(corrections)
            dy = sum(value[1] for value in corrections) / len(corrections)
            root = pose[root_name]
            pose[root_name] = Transform(root.x + dx, root.y + dy,
                                        root.rotation, root.sx, root.sy)
        return pose, contacts
    def sample(self, t, events=(), cues=()):
        if not isfinite(t) or t < 0:
            raise ValueError("invalid time")
        pose = {n: b.rest for n, b in self.rig.bones.items()}
        channels = {}
        travel = 0.
        for event in events:
            if event.name not in MOTION_NAMES:
                raise ValueError("unknown motion " + event.name)
            travel += event.displacement(t) * (1.6 if event.name == "run" else 1.0)
            channels[event.name] = max(channels.get(event.name, 0.), event.weight(t))

        walk, run, jump = (channels.get(n, 0.) for n in ("walk", "run", "jump"))
        active_locomotion_starts = [event.start for event in events
                                    if event.name in ("walk", "run")
                                    and event.weight(t) > 0.]
        locomotion_origin = max(active_locomotion_starts, default=0.)
        phase = 2*pi*(t-locomotion_origin)*(1.5+1.2*run)
        speed = walk + 2*run

        def rotate(name, delta):
            if name in pose:
                p = pose[name]
                pose[name] = Transform(p.x, p.y, p.rotation+delta, p.sx, p.sy)

        def shift(name, dx=0., dy=0., rotation=0., sx=1., sy=1.):
            if name in pose:
                p = pose[name]
                pose[name] = Transform(p.x+dx, p.y+dy, p.rotation+rotation,
                                       p.sx*sx, p.sy*sy)

        # Locomotion: alternating hip drive, knee lift, ankle roll and
        # counter-swinging arms. A second harmonic adds a soft vertical bounce.
        stride_wave = sin(phase)
        for side, sign in (("left", 1), ("right", -1)):
            swing = stride_wave*sign*speed
            knee_lift = max(0., -swing)
            toe_off = max(0., swing)
            rotate(side+"_upper_leg", swing*.45)
            rotate(side+"_lower_leg", knee_lift*.7 + toe_off*.08)
            rotate(side+"_foot", -swing*.16 + toe_off*.07)
            rotate(side+"_upper_arm", -swing*.35)
            rotate(side+"_lower_arm", max(0., swing)*.25 + knee_lift*.05)
            rotate(side+"_upper_leg", jump*sign*.35)
            rotate(side+"_lower_leg", jump*.65)
        # Keep the head calmer than the pelvis so the character does not bob
        # as a rigid block while moving.
        rotate("head", -abs(stride_wave)*speed*.018)


        attack = channels.get("attack", 0.)
        # Give attacks a readable three-part performance: anticipation, strike,
        # and follow-through. The event envelope still controls overall strength.
        attack_windup = attack_strike = attack_follow = 0.
        for event in events:
            if event.name != "attack":
                continue
            u = max(0., min(1., (t - event.start) / (event.end - event.start)))
            weight = event.weight(t)
            windup = 1. - apply_easing(min(1., u / .32), "smootherstep")
            strike = apply_easing(min(1., u / .32), "smootherstep") * (
                1. - apply_easing(max(0., (u - .32) / .38), "smootherstep"))
            follow = apply_easing(max(0., (u - .58) / .42), "smootherstep")
            attack_windup = max(attack_windup, weight * windup)
            attack_strike = max(attack_strike, weight * strike)
            attack_follow = max(attack_follow, weight * follow)
        hurt = channels.get("hurt", 0.)
        fall = channels.get("fall", 0.)
        get_up = channels.get("get_up", 0.)
        dodge = channels.get("dodge", 0.)
        block = channels.get("block", 0.)
        sit = channels.get("sit", 0.)
        talk = channels.get("talk", 0.)
        point = channels.get("point", 0.)
        celebrate = channels.get("celebrate", 0.)
        cry = channels.get("cry", 0.)
        sneak = channels.get("sneak", 0.)
        land = channels.get("land", 0.)
        wave = channels.get("wave", 0.)
        look = channels.get("look_around", 0.)

        # Strong readable silhouette beats based on the reference action sheet.
        # Anticipation, recoil and follow-through keep the full silhouette readable.
        rotate("torso", run*.12 + jump*.08 - sneak*.18 + sit*.55
               + dodge*.28 - fall*.5 + get_up*-.42 + land*-.12
               + attack_windup*.12 - attack_strike*.08 + attack_follow*.06)
        rotate("head", look*(.28 + .06*sin(t*3.7)) + hurt*-.22 + cry*.18
               + jump*-.08 + land*.1)
        rotate("left_upper_arm", block*-.95 + celebrate*-.75 + cry*.65
               + jump*-.72 + land*.32 + get_up*.95 + fall*.4)
        rotate("right_upper_arm", attack*-1.45 + attack_windup*.32
               + attack_follow*-.16 + block*.95 + point*-1.05
               + wave*(.9 + .25*sin(t*10)) + celebrate*.85
               + jump*.72 + land*-.32 + get_up*-.95 + fall*-.4)
        rotate("right_lower_arm", attack*-.7 - attack_windup*.22
               + attack_strike*-.12 + attack_follow*.18
               + block*-.45 + point*.25 + wave*.45
               + jump*-.35 + land*.2 + get_up*-.65 + hurt*.5)
        rotate("left_lower_arm", block*.65 + celebrate*-.35 + cry*.35
               + jump*.35 + land*-.2 + get_up*.65 + hurt*-.5)
        rotate("left_upper_leg", dodge*.65 + fall*.45 + sit*-.7 + get_up*.3)
        rotate("right_upper_leg", dodge*-.65 + fall*.45 + sit*.7 + get_up*-.3)
        rotate("left_lower_leg", fall*.9 + sit*.85 + get_up*-.5 + land*.55)
        rotate("right_lower_leg", fall*.9 + sit*-.85 + get_up*-.5 + land*.55)
        rotate("left_foot", land*-.22)
        rotate("right_foot", land*-.22)

        # Impact recoil and evasive/acting body offsets.
        shift("root",
              dx=travel + dodge*(-18.) + hurt*(-5.),
              dy=-abs(sin(phase))*speed*2 - jump*18 + fall*20 + sit*10
                 - get_up*14 - land*7,
              rotation=fall*1.05 + dodge*.12 - hurt*.16
                       + stride_wave*speed*.018,
              sy=1. - land*.12 - jump*.035 + get_up*.025)
        # Pelvis/torso counterbalance shifts weight over the supporting leg.
        # The lateral sway is deliberately small to preserve a clean silhouette.
        shift("torso", dx=sin(phase)*speed*1.5 + attack*5 - hurt*4,
              dy=attack*-2 + hurt*5,
              rotation=cos(phase)*speed*.035 + attack*.24 + hurt*-.32 + block*.1)
        shift("head", dy=talk*(1.2*sin(t*13)) + cry*2)

        pose = breathing(pose, t, amplitude=.015*(1-max(walk, run, jump, fall, attack)))
        return combine(pose, self.poses, cues, t)
