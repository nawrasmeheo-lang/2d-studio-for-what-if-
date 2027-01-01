import unittest

from rig2d.cinematic_director import plan_camera_keys


class CinematicDirectorTests(unittest.TestCase):
    def test_close_up_favors_speaking_character_and_has_three_keys(self):
        shot = {
            "duration": 5, "shot_type": "close-up", "mood": "tense",
            "actors": [
                {"name": "Ari", "start": [.2, .8], "end": [.3, .8]},
                {"name": "Mira", "start": [.8, .8], "end": [.7, .8]},
            ],
            "dialogue": [{"character": "Mira", "lines": [{"text": "Hello"}]}],
        }
        keys = plan_camera_keys(shot, (1000, 600))
        self.assertEqual(len(keys), 3)
        self.assertGreater(keys[0]["zoom"], 1.0)
        self.assertGreater(keys[1]["time"], 0)
        self.assertAlmostEqual(keys[0]["center"][0], 800)

    def test_group_wide_framing_tracks_group_and_respects_bounds(self):
        shot = {"duration": 4, "shot_type": "wide", "camera_direction": "pan right",
                "actors": [{"name": "A", "start": [.1, .8], "end": [.2, .8]},
                           {"name": "B", "start": [.9, .8], "end": [.8, .8]}]}
        keys = plan_camera_keys(shot, (640, 360))
        self.assertAlmostEqual(keys[0]["center"][0], 320)
        self.assertTrue(all(0 <= key["center"][0] <= 640 for key in keys))

    def test_static_camera_does_not_drift(self):
        shot = {"duration": 3, "shot_type": "medium", "camera_direction": "static",
                "actors": [{"name": "A", "start": [.5, .5], "end": [.9, .9]}]}
        keys = plan_camera_keys(shot, (640, 360))
        self.assertEqual(keys[0]["center"], keys[-1]["center"])
        self.assertEqual(keys[0]["zoom"], keys[-1]["zoom"])

    def test_rejects_missing_actor_or_invalid_duration(self):
        with self.assertRaises(ValueError):
            plan_camera_keys({"duration": 3, "actors": []}, (640, 360))
        with self.assertRaises(ValueError):
            plan_camera_keys({"duration": 0, "actors": [{"name": "A"}]}, (640, 360))


if __name__ == "__main__":
    unittest.main()
