import unittest

from rig2d.environment import Environment, EnvironmentProp
from rig2d.story_adapter import resolve_prop_events


class StoryPropAdapterTests(unittest.TestCase):
    def setUp(self):
        self.environment = Environment(
            (640, 360), (),
            {"center": (320, 300)},
            (EnvironmentProp("iron-sword", "Iron sword", "weapons_tools",
                            "props/sword.png", (200, 250), (80, 16),
                            interaction="pickup"),)
        )

    def test_resolves_named_story_prop_and_converts_normalized_position(self):
        shot = {"duration": 4, "prop_events": [
            {"prop_name": "Iron sword", "action": "move", "start": 1, "end": 2,
             "position": [0.75, 0.5]}
        ]}
        events = resolve_prop_events(shot, self.environment)
        self.assertEqual(events[0]["prop_id"], "iron-sword")
        self.assertEqual(events[0]["position"], [480.0, 180.0])

    def test_rejects_story_action_for_missing_prop(self):
        shot = {"duration": 4, "prop_events": [
            {"prop_name": "Golden key", "action": "pickup", "start": 1, "end": 1.2,
             "attachment": "hero.right_hand"}
        ]}
        with self.assertRaisesRegex(ValueError, "not present"):
            resolve_prop_events(shot, self.environment)


if __name__ == "__main__":
    unittest.main()
