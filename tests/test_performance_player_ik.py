import unittest

from rig2d.core import Bone, Rig, Transform
from rig2d.actor_ik import IKTargetEvent
from rig2d.playback import PerformancePlayer


class DummyCharacter:
    def __init__(self):
        self.rig = Rig([
            Bone("root", None, Transform()),
            Bone("upper", "root", Transform(10, 0)),
            Bone("hand", "upper", Transform(10, 0)),
        ])
        self.parts = []


class PerformancePlayerIKTests(unittest.TestCase):
    def test_world_space_ik_is_converted_to_character_canvas_and_attachment_exposed(self):
        player = PerformancePlayer(
            DummyCharacter(),
            ik_events=(IKTargetEvent(
                0, 1, "root", "upper", "hand", (110, 110),
                fade_in=0, fade_out=0, space="world",
            ),),
            attachment_points={"right_hand": ("hand", (0, 0))},
        )
        player.set_ik_world_transform((100, 100), (0, 0), 1)
        player._step(.5)
        point = player.attachment_positions()["right_hand"]
        self.assertAlmostEqual(point[0], 10, places=5)
        self.assertAlmostEqual(point[1], 10, places=5)

    def test_world_ik_requires_actor_placement(self):
        player = PerformancePlayer(
            DummyCharacter(),
            ik_events=(IKTargetEvent(
                0, 1, "root", "upper", "hand", (10, 10), space="world",
            ),),
        )
        with self.assertRaisesRegex(ValueError, "require an actor placement"):
            player._step(.5)


if __name__ == "__main__":
    unittest.main()
