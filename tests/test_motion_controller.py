import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.core import Bone, Rig, Transform
from rig2d.motion_controller import MotionController, MotionEvent
from rig2d.secondary import FootLock


class ReferenceMotionTests(unittest.TestCase):
    def setUp(self):
        names = [
            ("root", None), ("torso", "root"), ("head", "torso"),
            ("left_upper_arm", "torso"), ("left_lower_arm", "left_upper_arm"),
            ("left_hand", "left_lower_arm"), ("right_upper_arm", "torso"),
            ("right_lower_arm", "right_upper_arm"), ("right_hand", "right_lower_arm"),
            ("left_upper_leg", "root"), ("left_lower_leg", "left_upper_leg"),
            ("left_foot", "left_lower_leg"), ("right_upper_leg", "root"),
            ("right_lower_leg", "right_upper_leg"), ("right_foot", "right_lower_leg"),
        ]
        self.rig = Rig([Bone(name, parent, Transform(0, 8 if parent else 0))
                        for name, parent in names])
        self.controller = MotionController(self.rig)

    def test_reference_action_vocabulary_changes_distinct_bones(self):
        actions = ("attack", "hurt", "fall", "get_up", "dodge", "block",
                   "sit", "talk", "point", "celebrate", "cry", "sneak",
                   "land", "wave", "look_around")
        poses = {}
        for action in actions:
            event = MotionEvent(0, 1, action)
            poses[action] = self.controller.sample(.5, (event,))
        self.assertNotEqual(poses["attack"]["right_upper_arm"].rotation,
                            poses["idle"]["right_upper_arm"].rotation
                            if "idle" in poses else 0.0)
        self.assertNotEqual(poses["fall"]["root"].y, poses["get_up"]["root"].y)
        self.assertNotEqual(poses["point"]["right_upper_arm"].rotation,
                            poses["block"]["right_upper_arm"].rotation)

    def test_jump_land_and_get_up_use_full_body_counterposes(self):
        jump = self.controller.sample(.5, (MotionEvent(0, 1, "jump"),))
        land = self.controller.sample(.5, (MotionEvent(0, 1, "land"),))
        get_up = self.controller.sample(.5, (MotionEvent(0, 1, "get_up"),))
        rest = self.controller.sample(.5)
        self.assertLess(jump["left_upper_arm"].rotation, rest["left_upper_arm"].rotation)
        self.assertGreater(jump["right_upper_arm"].rotation, rest["right_upper_arm"].rotation)
        self.assertLess(land["root"].sy, rest["root"].sy)
        self.assertNotEqual(get_up["left_upper_arm"].rotation, rest["left_upper_arm"].rotation)
        self.assertNotEqual(get_up["right_upper_arm"].rotation, rest["right_upper_arm"].rotation)

    def test_walk_and_run_keep_signed_travel_and_loop_motion(self):
        walk = self.controller.sample(.5, (MotionEvent(0, 1, "walk", .8, -100),))
        run = self.controller.sample(.5, (MotionEvent(0, 1, "run", .8, -100),))
        self.assertLess(walk["root"].x, 0)
        self.assertLess(run["root"].x, walk["root"].x)
        self.assertNotEqual(walk["left_upper_leg"].rotation,
                            run["left_upper_leg"].rotation)

    def test_motion_envelopes_fade_in_and_out_without_discontinuities(self):
        event = MotionEvent(1, 3, "attack", fade_in=.4, fade_out=.5)
        self.assertEqual(event.weight(.9), 0.)
        self.assertEqual(event.weight(3.), 0.)
        self.assertLess(event.weight(1.02), event.weight(1.2))
        self.assertGreater(event.weight(2.5), 0.)
        self.assertLess(event.weight(2.98), event.weight(2.7))
        self.assertAlmostEqual(event.weight(2.), 1., places=7)

    def test_locomotion_phase_is_relative_to_event_start(self):
        first = MotionEvent(0, 1, "walk", fade_in=.01, fade_out=.01)
        delayed = MotionEvent(.5, 1.5, "walk", fade_in=.01, fade_out=.01)
        a = self.controller.sample(.3, (first,))
        b = self.controller.sample(.8, (delayed,))
        self.assertAlmostEqual(a["left_upper_leg"].rotation,
                               b["left_upper_leg"].rotation, places=10)
        self.assertAlmostEqual(a["torso"].rotation, b["torso"].rotation, places=10)
        self.assertAlmostEqual(a["torso"].x, b["torso"].x, places=10)

    def test_gait_adds_opposed_ankle_roll_and_head_stabilization(self):
        event = MotionEvent(0, 2, "walk", fade_in=.01, fade_out=.01)
        pose = self.controller.sample(1 / 6, (event,))
        self.assertLess(pose["left_foot"].rotation, 0.)
        self.assertGreater(pose["right_foot"].rotation, 0.)
        self.assertNotEqual(pose["root"].rotation, 0.)
        self.assertNotEqual(pose["head"].rotation, 0.)

    def test_locomotion_moves_torso_weight_between_support_sides(self):
        event = MotionEvent(0, 2, "walk", fade_in=.01, fade_out=.01)
        left_shift = self.controller.sample(1 / 6, (event,))["torso"].x
        right_shift = self.controller.sample(.5, (event,))["torso"].x
        self.assertGreater(left_shift, 0.)
        self.assertLess(right_shift, 0.)

    def test_attack_has_anticipation_strike_and_follow_through(self):
        event = MotionEvent(0, 1, "attack", fade_in=.02, fade_out=.02)
        windup = self.controller.sample(.12, (event,))
        strike = self.controller.sample(.48, (event,))
        follow = self.controller.sample(.88, (event,))
        self.assertGreater(windup["torso"].rotation, strike["torso"].rotation)
        self.assertGreater(follow["torso"].rotation, strike["torso"].rotation)
        self.assertNotEqual(windup["right_upper_arm"].rotation,
                            strike["right_upper_arm"].rotation)
        self.assertNotEqual(follow["right_lower_arm"].rotation,
                            strike["right_lower_arm"].rotation)

    def test_motion_fade_curves_are_configurable(self):
        smooth = MotionEvent(0, 2, "talk", fade_in=.5, fade_out=.5,
                             fade_curve="smoothstep")
        smoother = MotionEvent(0, 2, "talk", fade_in=.5, fade_out=.5,
                               fade_curve="smootherstep")
        self.assertLess(smoother.weight(.125), smooth.weight(.125))
        self.assertGreater(smoother.weight(.375), smooth.weight(.375))
        self.assertEqual(smoother.weight(0), 0.0)
        self.assertEqual(smoother.weight(2), 0.0)
        self.assertAlmostEqual(smoother.weight(.5), 1.0)

    def test_overlapping_fades_have_a_smooth_symmetric_peak(self):
        event = MotionEvent(0, 1, "attack", fade_in=.8, fade_out=.8)
        center = event.weight(.5)
        left = event.weight(.49)
        right = event.weight(.51)
        self.assertGreater(center, left)
        self.assertGreater(center, right)
        self.assertAlmostEqual(left, right, places=10)
        slope_left = (center - event.weight(.499)) / .001
        slope_right = (event.weight(.501) - center) / .001
        self.assertAlmostEqual(slope_left, -slope_right, delta=.02)

    def test_easing_presets_are_bounded_and_monotonic(self):
        from rig2d.easing import apply_easing
        for curve in ("ease_in_cubic", "ease_out_cubic", "ease_in_out_cubic", "sine"):
            samples = [apply_easing(i / 100, curve) for i in range(101)]
            self.assertEqual(samples[0], 0.0)
            self.assertEqual(samples[-1], 1.0)
            self.assertTrue(all(0.0 <= value <= 1.0 for value in samples))
            self.assertEqual(samples, sorted(samples))

    def test_invalid_fade_curve_is_rejected(self):
        with self.assertRaises(ValueError):
            MotionEvent(0, 1, "talk", fade_curve="springy-mystery")

    def test_invalid_motion_and_non_locomotion_travel_rejected(self):
        with self.assertRaises(ValueError):
            MotionEvent(0, 1, "teleport")
        with self.assertRaises(ValueError):
            MotionEvent(0, 1, "attack", travel=10)
        with self.assertRaises(ValueError):
            MotionEvent(0, 1, "walk", fade_in=-.1)


    def test_motion_event_uses_hold_envelope_not_sine_pulse(self):
        event = MotionEvent(0, 2, "block", fade_in=.2, fade_out=.2)
        self.assertAlmostEqual(event.weight(.5), 1.0)
        self.assertAlmostEqual(event.weight(1.0), 1.0)
        self.assertLess(event.weight(.05), event.weight(.1))
        self.assertLess(event.weight(1.95), event.weight(1.8))

    def test_contact_aware_sampling_returns_stable_foot_anchors(self):
        event = MotionEvent(0, 2, "walk", strength=1.0, travel=80)
        pose, contacts = self.controller.sample_with_contacts(
            .35, (event,), ground_y=0.0
        )
        self.assertEqual(set(contacts), {"left_foot", "right_foot"})
        self.assertTrue(any(state.planted for state in contacts.values()))
        pose2, contacts2 = self.controller.sample_with_contacts(
            .38, (event,), contact_state=contacts, ground_y=0.0
        )
        for name, state in contacts2.items():
            if state.planted and contacts[name].planted:
                self.assertEqual(state.anchor, contacts[name].anchor)
        self.assertIn("root", pose2)
        _, released = self.controller.sample_with_contacts(
            2.1, (event,), contact_state=contacts2, ground_y=0.0
        )
        self.assertFalse(any(state.planted for state in released.values()))

    def test_contact_sampling_rejects_malformed_state(self):
        event = MotionEvent(0, 2, "walk", travel=80)
        with self.assertRaises(TypeError):
            self.controller.sample_with_contacts(.4, (event,), contact_state=[])
        with self.assertRaises(ValueError):
            self.controller.sample_with_contacts(.4, (event,), contact_state={"left_foot": "planted"})
        with self.assertRaises(ValueError):
            self.controller.sample_with_contacts(.4, (event,), contact_state={"unknown_foot": FootLock()})

    def test_contact_sampling_is_deterministic_and_validates_ground(self):
        event = MotionEvent(0, 2, "run", travel=120)
        a = self.controller.sample_with_contacts(.4, (event,), ground_y=0.0)
        b = self.controller.sample_with_contacts(.4, (event,), ground_y=0.0)
        self.assertEqual(a, b)
        with self.assertRaises(ValueError):
            self.controller.sample_with_contacts(.4, (event,), ground_y=float("nan"))


if __name__ == "__main__":
    unittest.main()
