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

    def test_unified_scene_session_renders_held_prop_at_actor_socket(self):
        import tempfile
        from pathlib import Path
        from PIL import Image
        from rig2d.environment import Environment
        from rig2d.environment_render import EnvironmentRenderer
        from rig2d.camera2d import CameraState
        from rig2d.actor_surface import ActorPlacement
        from rig2d.unified_scene_session import ActorTrack, UnifiedSceneSession

        class Player:
            def frame(self, time, size, quality=2, safe=True):
                return Image.new("RGBA", size, (0, 0, 0, 0))
            def attachment_positions(self):
                return {"right_hand": (20, 30)}

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            Image.new("RGBA", (200, 200), (0, 0, 0, 0)).save(root / "background.png")
            Image.new("RGBA", (4, 4), (255, 0, 0, 255)).save(root / "sword.png")
            prop = EnvironmentProp(
                "sword", "Sword", "weapons_tools", "sword.png",
                (10, 10), (4, 4), interaction="pickup",
            )
            env = Environment((200, 200), (), {"center": (100, 100)}, (prop,))
            player = Player()
            track = ActorTrack(
                player, lambda time: ActorPlacement((100, 100), (10, 10), scale=2),
                "ari_1", ("Ari",),
            )
            session = UnifiedSceneSession(
                EnvironmentRenderer(root), env, (track,),
                (PropEvent(0, 0, "sword", "pickup", attachment="Ari.right_hand"),),
            )
            frame = session.frame(0, CameraState((100, 100)), (200, 200))
            self.assertEqual(frame.getpixel((120, 140)), (255, 0, 0, 255))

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
