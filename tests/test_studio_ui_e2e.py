"""Offscreen Qt integration tests for the real desktop studio window.

These tests exercise actual widgets and signal wiring without requiring a display
server, user input, AI credentials, or external services.
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("PySide6", reason="desktop UI tests require PySide6")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from PIL import Image
from types import SimpleNamespace
from rig2d.core import Bone, Rig, Transform

from main import Editor


class StudioUiEndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.editor = Editor()
        self.editor.show()
        self.app.processEvents()

    def tearDown(self):
        self.editor.timer.stop()
        with patch(
            "main.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Discard,
        ):
            self.editor.close()
        self.editor.deleteLater()
        self.app.processEvents()

    def button(self, text):
        matches = [
            button for button in self.editor.findChildren(QPushButton)
            if button.text() == text
        ]
        self.assertTrue(matches, f"UI button not found: {text}")
        return matches[0]

    def test_scene_controls_update_visible_scene_and_stage(self):
        self.button("＋ New").click()
        self.app.processEvents()
        self.assertEqual(self.editor.scene_select.currentIndex(), 3)
        self.assertEqual(self.editor.active_scene, 3)

        self.editor.stage.add_prop("tree")
        self.app.processEvents()
        self.assertEqual(self.editor.prop_list.count(), 1)
        self.assertIn("Tree", self.editor.prop_list.item(0).text())

        self.button("Duplicate").click()
        self.app.processEvents()
        self.assertEqual(self.editor.scene_select.currentIndex(), 4)
        self.assertEqual(len(self.editor.stage.objects), 1)
        self.assertEqual(self.editor.stage.objects[0]["kind"], "tree")

        with patch("main.QInputDialog.getText", return_value=("Closing", True)):
            self.button("Rename").click()
        self.app.processEvents()
        self.assertEqual(self.editor.scene_select.currentText(), "Closing")

        with patch(
            "main.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            self.button("Delete").click()
        self.app.processEvents()
        self.assertEqual(self.editor.scene_select.count(), 4)
        self.assertNotIn("Closing", [
            self.editor.scene_select.itemText(i)
            for i in range(self.editor.scene_select.count())
        ])

    def test_rig_reference_export_writes_every_reported_file(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("main.QFileDialog.getExistingDirectory", return_value=folder):
                with patch.object(self.editor, "run_ai", side_effect=lambda task: task()):
                    self.editor.ai_export_rig_reference()
            prompt = Path(folder) / "rig_reference_prompt.txt"
            schema = Path(folder) / "rig_schema.json"
            visual = Path(folder) / "visual_style_reference.txt"
            self.assertTrue(prompt.is_file())
            self.assertTrue(schema.is_file())
            self.assertTrue(visual.is_file())
            self.assertIn("VISUAL STYLE REFERENCE", prompt.read_text(encoding="utf-8"))
            self.assertIn("bone_hierarchy", schema.read_text(encoding="utf-8"))
            self.assertTrue(visual.read_text(encoding="utf-8").strip())

    def test_timeline_controls_create_seek_and_delete_keyframe(self):
        self.editor.slider.setValue(12)
        self.editor.stage.pose["head"][2] = 35
        self.button("◆ Add keyframe").click()
        self.app.processEvents()
        self.assertIn(12, self.editor.keys)
        self.assertEqual(self.editor.keys[12]["head"][2], 35)

        self.editor.slider.setValue(24)
        self.editor.stage.pose["head"][2] = 55
        self.editor.key()
        self.editor.slider.setValue(18)
        self.assertAlmostEqual(self.editor.stage.pose["head"][2], 45)

        self.editor.slider.setValue(24)
        self.button("Delete key at frame").click()
        self.app.processEvents()
        self.assertNotIn(24, self.editor.keys)
        self.assertIn(12, self.editor.keys)

    def test_rig_tool_can_drag_a_loaded_character_bone_in_viewport(self):
        stage = self.editor.stage
        stage.actor = SimpleNamespace(
            rig=Rig([
                Bone("root", None, Transform(x=50, y=50)),
                Bone("head", "root", Transform(x=0, y=-25)),
            ]),
            parts=[SimpleNamespace(texture=Image.new("RGBA", (100, 100)))],
        )
        stage.actor_pose = {}
        stage.tool = "rig"
        stage.resize(600, 400)
        stage.show()
        self.app.processEvents()

        pivot = stage.actor_bone_screen_position("head")
        start = pivot.toPoint()
        target = start + QPoint(30, 12)
        QTest.mousePress(stage, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(stage, target, 100)
        QTest.mouseRelease(stage, Qt.MouseButton.LeftButton, pos=target)
        self.app.processEvents()

        self.assertIn("head", stage.actor_pose)
        self.assertNotEqual(stage.actor_pose["head"][2], 0)

    def test_scene_store_does_not_create_empty_actor_keyframe(self):
        self.editor.stage.actor = object()
        self.editor.stage.actor_pose = {}
        self.editor.slider.setValue(17)
        self.editor._store_active_scene()
        self.assertNotIn(17, self.editor.scene_actor_poses.get("0", {}))

    def test_delete_keyframe_removes_actor_only_key(self):
        self.editor.keys = {}
        self.editor.scene_keys["0"] = self.editor.keys
        self.editor.scene_actor_poses["0"] = {12: {"head": [0, 0, 35]}}
        self.editor.slider.setValue(12)
        self.button("Delete key at frame").click()
        self.app.processEvents()
        self.assertNotIn(12, self.editor.scene_actor_poses["0"])
        self.assertEqual(self.editor.keys, {})

    def test_invalid_project_is_rejected_without_mutating_current_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "invalid-actor-keys.whatif"
            self.editor.stage.add_prop("lamp")
            with patch("main.QFileDialog.getSaveFileName", return_value=(str(project), "")):
                self.assertTrue(self.editor.save())
            data = json.loads(project.read_text(encoding="utf-8"))
            data["scenes"]["0"]["actor_keys"] = {"12": {"head": [0, 20]}}
            project.write_text(json.dumps(data), encoding="utf-8")
            original_objects = [dict(item) for item in self.editor.stage.objects]
            original_names = list(self.editor.scene_catalog.names)
            original_path = self.editor.project_path
            with patch("main.QFileDialog.getOpenFileName", return_value=(str(project), "")):
                with patch("main.QMessageBox.critical") as error_dialog:
                    self.editor.load()
            error_dialog.assert_called_once()
            self.assertEqual(self.editor.stage.objects, original_objects)
            self.assertEqual(list(self.editor.scene_catalog.names), original_names)
            self.assertEqual(self.editor.project_path, original_path)

    def test_invalid_scene_transform_is_rejected_without_mutating_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / "invalid-transform.whatif"
            self.editor.stage.add_prop("lamp")
            with patch("main.QFileDialog.getSaveFileName", return_value=(str(project), "")):
                self.assertTrue(self.editor.save())
            data = json.loads(project.read_text(encoding="utf-8"))
            data["scenes"]["0"]["objects"][0]["scale"] = float("nan")
            project.write_text(json.dumps(data), encoding="utf-8")
            original_objects = [dict(item) for item in self.editor.stage.objects]
            with patch("main.QFileDialog.getOpenFileName", return_value=(str(project), "")):
                with patch("main.QMessageBox.critical") as error_dialog:
                    self.editor.load()
            error_dialog.assert_called_once()
            self.assertEqual(self.editor.stage.objects, original_objects)

    def test_save_and_reopen_round_trip_restores_scenes_props_and_timeline(self):
        with tempfile.TemporaryDirectory() as folder:
            project = str(Path(folder) / "ui-roundtrip.whatif")
            self.editor.fps = 30
            self.editor.frame_count = 360
            self.editor.stage.add_prop("lamp")
            self.editor.slider.setValue(8)
            self.editor.stage.pose["right_arm"][2] = 42
            self.editor.key()
            self.editor.add_scene()
            self.editor.stage.add_prop("chair")

            with patch("main.QFileDialog.getSaveFileName", return_value=(project, "")):
                self.assertTrue(self.editor.save())
            self.assertTrue(Path(project).is_file())
            self.assertFalse(self.editor.is_dirty)

            reopened = Editor()
            try:
                with patch("main.QFileDialog.getOpenFileName", return_value=(project, "")):
                    reopened.load()
                self.app.processEvents()
                self.assertEqual(reopened.scene_catalog.names, self.editor.scene_catalog.names)
                self.assertEqual(reopened.active_scene, 3)
                self.assertEqual(reopened.fps, 30)
                self.assertEqual(reopened.frame_count, 360)
                self.assertEqual(reopened.slider.maximum(), 360)
                self.assertEqual([obj["kind"] for obj in reopened.stage.objects], ["chair"])
                self.assertIn(8, reopened.scene_keys["0"])
                self.assertEqual(reopened.scene_keys["0"][8]["right_arm"][2], 42)
                self.assertFalse(reopened.is_dirty)
            finally:
                reopened.timer.stop()
                with patch(
                    "main.QMessageBox.question",
                    return_value=QMessageBox.StandardButton.Discard,
                ):
                    reopened.close()
                reopened.deleteLater()
                self.app.processEvents()


if __name__ == "__main__":
    unittest.main()
