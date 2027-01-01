import unittest

from rig2d.environment import EnvironmentProp
from rig2d.prop_system import PropEvent, sample_prop_poses


class PropSystemTests(unittest.TestCase):
    def setUp(self):
        self.prop = EnvironmentProp(
            "sword", "Iron sword", "weapons_tools", "sword.png",
            (100, 120), (80, 16), interaction="pickup",
            states={"default": "sword.png", "broken": "broken.png"},
        )

    def test_move_interpolates_and_sampling_is_deterministic(self):
        event = PropEvent(1, 3, "sword", "move", position=(300, 120))
        first = sample_prop_poses((self.prop,), (event,), 2)[0]
        second = sample_prop_poses((self.prop,), (event,), 2)[0]
        self.assertEqual(first, second)
        self.assertEqual(first.position, (200.0, 120.0))

    def test_pickup_and_drop_attachment(self):
        events = (
            PropEvent(1, 1, "sword", "pickup", attachment="hero.right_hand"),
            PropEvent(2, 2, "sword", "drop", position=(220, 180)),
        )
        picked = sample_prop_poses((self.prop,), events, 1.5)[0]
        dropped = sample_prop_poses((self.prop,), events, 2.5)[0]
        self.assertEqual(picked.attachment, "hero.right_hand")
        self.assertIsNone(dropped.attachment)
        self.assertEqual(dropped.position, (220.0, 180.0))

    def test_state_visibility_and_asset_switch(self):
        events = (
            PropEvent(1, 1, "sword", "set_state", state="broken"),
            PropEvent(2, 2, "sword", "hide"),
        )
        pose = sample_prop_poses((self.prop,), events, 3)[0]
        self.assertEqual(pose.state, "broken")
        self.assertEqual(pose.asset, "broken.png")
        self.assertFalse(pose.visible)

    def test_later_move_event_deterministically_supersedes_earlier(self):
        events = (
            PropEvent(1, 5, "sword", "move", position=(300, 120)),
            PropEvent(2, 4, "sword", "move", position=(500, 120)),
        )
        pose = sample_prop_poses((self.prop,), events, 3)[0]
        self.assertEqual(pose.position, (300.0, 120.0))

    def test_rejects_unknown_props_and_invalid_events(self):
        with self.assertRaises(ValueError):
            sample_prop_poses((self.prop,), (PropEvent(0, 1, "missing", "hide"),), 0)
        with self.assertRaises(ValueError):
            PropEvent(2, 1, "sword", "hide")
        with self.assertRaises(ValueError):
            PropEvent(0, 1, "sword", "move")
    def test_drop_then_move_uses_drop_position_as_next_segment_origin(self):
        events = (
            PropEvent(0, 0, "sword", "drop", position=(200, 120)),
            PropEvent(1, 3, "sword", "move", position=(400, 120)),
        )
        pose = sample_prop_poses((self.prop,), events, 2)[0]
        self.assertEqual(pose.position, (300.0, 120.0))

    def test_rejects_unknown_named_visual_state(self):
        with self.assertRaisesRegex(ValueError, "no visual state"):
            sample_prop_poses(
                (self.prop,), (PropEvent(0, 0, "sword", "set_state", state="glowing"),), 0
            )


if __name__ == "__main__":
    unittest.main()
