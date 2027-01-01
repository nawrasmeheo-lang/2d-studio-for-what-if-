import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from run_story_studio import _load_checkpoint, _stage, run_story_studio


class ProductionCheckpointTests(unittest.TestCase):
    def test_checkpoint_is_reused_only_for_same_story_and_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "checkpoint.json"
            settings = {"provider": "gemini"}
            first = _load_checkpoint(path, "abc", settings)
            first["stages"]["story_plan"] = {"status": "complete"}
            path.write_text(json.dumps(first), encoding="utf-8")
            self.assertEqual(_load_checkpoint(path, "abc", settings)["stages"],
                             first["stages"])
            self.assertEqual(_load_checkpoint(path, "changed", settings)["stages"], {})
            self.assertEqual(_load_checkpoint(path, "abc", {"provider": "openai"})["stages"], {})

    def test_stage_persists_failure_and_can_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "checkpoint.json"
            checkpoint = _load_checkpoint(path, "abc", {})
            with self.assertRaisesRegex(RuntimeError, "temporary"):
                _stage(checkpoint, "world", path,
                       lambda: (_ for _ in ()).throw(RuntimeError("temporary")))
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["stages"]["world"]["status"], "failed")
            artifact = Path(folder) / "world.json"
            artifact.write_text("{}", encoding="utf-8")
            result = _stage(checkpoint, "world", path,
                            lambda: {"artifact": str(artifact), "ready": True})
            self.assertTrue(result["ready"])
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))
                             ["stages"]["world"]["status"], "complete")

    def test_orchestrator_connects_all_stages_and_resumes_completed_run(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            story = root / "story.txt"
            story.write_text("A hero finds a hidden city.", encoding="utf-8")
            output = root / "episode.mp4"
            plan = root / "plan.json"
            world = root / "world_manifest.json"
            directed = root / "directed_scene_manifest.json"
            scene = root / "scene-0001.json"
            for item in (plan, world, directed, scene):
                item.write_text("{}", encoding="utf-8")
            calls = []
            def stage(name, artifact, result=None):
                calls.append(name)
                return {"artifact": str(artifact), **(result or {})}
            def render_stage(*args):
                output.write_bytes(b"mock mp4 artifact")
                return stage("render", output, {"result": {}})
            with patch("run_story_studio._plan", side_effect=lambda *a: stage("plan", plan)), \
                 patch("run_story_studio._world", side_effect=lambda *a: stage("world", world)), \
                 patch("run_story_studio._direct", side_effect=lambda *a: stage("direct", directed)), \
                 patch("run_story_studio._render", side_effect=render_stage):
                directed.write_text(json.dumps({"scene_manifests": [str(scene)]}),
                                    encoding="utf-8")
                first = run_story_studio(story, output, provider="gemini")
                second = run_story_studio(story, output, provider="gemini")
            self.assertEqual(first["status"], "complete")
            self.assertEqual(second["status"], "complete")
            self.assertEqual(calls, ["plan", "world", "direct", "render"])


if __name__ == "__main__":
    unittest.main()
