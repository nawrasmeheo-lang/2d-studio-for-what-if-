import json
import tempfile
import unittest
from pathlib import Path

from rig2d.episode_edit import build_episode_edit, preflight_episode


class EpisodeEditTests(unittest.TestCase):
    def _manifest(self, root, name, place, mood="calm"):
        env = root / (name + "_env.json")
        env.write_text(json.dumps({"version": 1, "size": [100, 100],
                                   "layers": [{"asset": "bg.png"}], "props": [], "anchors": {"center": [50, 80]}}))
        (root / "bg.png").write_bytes(b"x")
        (root / "ari.png").write_bytes(b"x")
        path = root / (name + ".scene.json")
        path.write_text(json.dumps({
            "version": 1, "environment": env.name, "duration": 3,
            "actors": [{"id": "ari", "asset": "ari.png", "anchor": "center",
                        "position": [20, 80], "motion": [{"start": 0, "end": 2, "name": "talk"}],
                        "face_events": [], "phonemes": []}],
            "prop_events": [], "camera": [{"time": 0, "center": [50, 50], "zoom": 1}],
            "metadata": {"place": place, "mood": mood, "dialogue": [
                {"character": "Ari", "lines": [{"text": "Hello", "start": 0.5, "end": 1.5}]}
            ]},
        }))
        return path

    def test_builds_edit_map_with_dialogue_cues_and_scene_transition(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a = self._manifest(root, "one", "room")
            b = self._manifest(root, "two", "city", "tense")
            plan = build_episode_edit([a, b])
            self.assertEqual(plan["shot_count"], 2)
            self.assertEqual(plan["duration"], 6)
            self.assertEqual(plan["timeline"][1]["transition_in"]["type"], "cut")
            self.assertEqual(plan["dialogue_cues"][1]["start"], 3.5)

    def test_crossfade_overlap_reduces_episode_duration_and_offsets_next_shot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a = self._manifest(root, "one", "room")
            b = self._manifest(root, "two", "room", "calm")
            plan = build_episode_edit([a, b], transition_seconds=0.2)
            self.assertAlmostEqual(plan["duration"], 5.8)
            self.assertAlmostEqual(plan["timeline"][1]["episode_in"], 2.8)
            self.assertEqual(plan["timeline"][1]["transition_in"]["type"], "crossfade")

    def test_preflight_reports_missing_actor_asset(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shot = self._manifest(root, "one", "room")
            data = json.loads(shot.read_text())
            data["actors"][0]["asset"] = "missing.png"
            shot.write_text(json.dumps(data))
            report = preflight_episode([shot])
            self.assertFalse(report["ok"])
            self.assertIn("missing actor asset", report["errors"][0]["error"])

    def test_rejects_path_traversal_and_invalid_transition(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shot = self._manifest(root, "one", "room")
            data = json.loads(shot.read_text())
            data["actors"][0]["asset"] = "../escape.png"
            shot.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, "preflight failed"):
                build_episode_edit([shot])
        with self.assertRaises(ValueError):
            build_episode_edit([], transition_seconds=2)


if __name__ == "__main__":
    unittest.main()
