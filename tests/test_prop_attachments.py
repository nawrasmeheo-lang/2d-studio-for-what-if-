import unittest

from rig2d.environment import EnvironmentProp
from rig2d.prop_system import PropEvent, sample_prop_poses, resolve_prop_attachments


class PropAttachmentTests(unittest.TestCase):
    def test_attached_prop_follows_resolved_actor_hand_position(self):
        prop = EnvironmentProp(
            "sword", "Sword", "weapons_tools", "sword.png",
            (10, 10), (20, 5), interaction="pickup",
        )
        events = (PropEvent(1, 1, "sword", "pickup", attachment="Ari.right_hand"),)
        pose = sample_prop_poses((prop,), events, 2)[0]
        self.assertEqual(pose.attachment, "Ari.right_hand")
        attached = resolve_prop_attachments((pose,), {"Ari.right_hand": (120, 80)})[0]
        self.assertEqual(attached.position, (120, 80))

    def test_missing_actor_socket_keeps_prop_at_last_world_position(self):
        prop = EnvironmentProp(
            "key", "Key", "decoration", "key.png",
            (10, 10), (12, 4), interaction="pickup",
        )
        pose = sample_prop_poses(
            (prop,), (PropEvent(0, 0, "key", "pickup", attachment="Unknown.hand"),), 1
        )[0]
        attached = resolve_prop_attachments((pose,), {})
        self.assertEqual(attached[0].position, (10, 10))

    def test_rejects_invalid_resolved_attachment(self):
        prop = EnvironmentProp(
            "coin", "Coin", "decoration", "coin.png",
            (10, 10), (4, 4),
        )
        pose = sample_prop_poses((prop,), (), 0)
        with self.assertRaises(ValueError):
            resolve_prop_attachments(pose, {"bad": (1, 2, 3)})


if __name__ == "__main__":
    unittest.main()
