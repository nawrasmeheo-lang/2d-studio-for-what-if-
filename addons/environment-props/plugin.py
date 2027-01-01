"""Environment props addon: interactive props, crafting-ready packs and building kits."""
import json
from pathlib import Path

from rig2d.addon_contributions import Contribution


class EnvironmentPropsAddon:
    def __init__(self):
        self._threads = []

    def start(self, context):
        context.services["contribute"](Contribution(
            "ui.panel", "environment-props.library", "Environment Props Pro",
            self.create_panel,
            metadata={"description": "AI world props, interactions, crafting and modular building"},
        ))
        context.services["contribute"](Contribution(
            "tool", "environment-props.generate", "AI: Build a detailed environment pack",
            self.generate,
        ))
        context.services["contribute"](Contribution(
            "tool", "environment-props.construct", "Build house from blueprint",
            self.construct,
        ))

    @staticmethod
    def create_panel(parent):
        from PySide6.QtWidgets import QGroupBox, QLabel, QVBoxLayout
        group = QGroupBox("ENVIRONMENT PROPS PRO — WORLD BUILDER")
        layout = QVBoxLayout(group)
        info = QLabel(
            "حوّل المكان إلى عالم غني بالأغراض المستقلة: أسلحة وأدوات، أثاث، مطبخ، "
            "مواد وقطع بناء، أبواب ونوافذ وأسقف، نباتات وزينة. لكل غرض موقع وحجم وعمق "
            "وتصنيف وتفاعل وحالات بصرية ونقاط تثبيت اختيارية. أنشئ أيضاً مخططات منازل "
            "مقسّمة إلى أساسات وجدران وأسقف ومراحل بناء مع مواد ومتطلبات. "
            "وتستطيع تنفيذ مخطط المنزل من أداة Build house from blueprint."
        )
        info.setWordWrap(True)
        layout.addWidget(info)
        capabilities = QLabel(
            "Pickup / Drop · Open / Close · Use / Activate · Break / Repair · "
            "Inventory / Recipes · Grid-snapped house blueprints"
        )
        capabilities.setWordWrap(True)
        layout.addWidget(capabilities)
        return group

    def generate(self, editor):
        from PySide6.QtCore import QObject, QThread, Signal
        from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

        class PropsWorker(QObject):
            finished = Signal(object)
            failed = Signal(str)

            def __init__(self, path, description, provider, mode, max_props, categories):
                super().__init__()
                self.path = path
                self.description = description
                self.provider = provider
                self.mode = mode
                self.max_props = max_props
                self.categories = categories

            def run(self):
                try:
                    from rig2d.environment_props import generate_environment_props
                    result = generate_environment_props(
                        self.path, self.description, provider=self.provider, resume=True,
                        mode=self.mode, max_props=self.max_props, categories=self.categories,
                        include_blueprints=self.mode in {"building", "complete"},
                    )
                    self.finished.emit(result)
                except Exception as exc:
                    self.failed.emit(str(exc))

        path, _ = QFileDialog.getOpenFileName(
            editor, "Choose environment.json", "", "Environment manifest (environment.json)"
        )
        if not path:
            return
        description, accepted = QInputDialog.getMultiLineText(
            editor, "World context",
            "Describe the place, its inhabitants and what should be happening there:",
            "A lived-in location with story-relevant objects, practical storage, work areas and clear paths for character action."
        )
        if not accepted or not description.strip():
            return
        modes = ["scene", "building", "complete"]
        mode, accepted = QInputDialog.getItem(
            editor, "Generation mode", "Choose scene dressing, a building kit, or both:",
            modes, 0, False
        )
        if not accepted:
            return
        categories = None
        if mode == "scene":
            options = [
                ("all", None), ("weapons_tools", ["weapons_tools"]),
                ("furniture", ["furniture"]), ("kitchen", ["kitchen"]),
                ("architecture", ["architecture"]), ("decoration", ["decoration"]),
                ("nature", ["nature"]), ("materials", ["materials"]),
                ("containers", ["containers"]),
            ]
            selected, accepted = QInputDialog.getItem(
                editor, "Category filter", "Choose a category or all categories:",
                [entry[0] for entry in options], 0, False
            )
            if not accepted:
                return
            categories = next(value for label, value in options if label == selected)
        max_props, accepted = QInputDialog.getInt(
            editor, "Object count", "Maximum generated objects:", 12, 1, 24, 1
        )
        if not accepted:
            return
        provider, accepted = QInputDialog.getItem(
            editor, "AI provider", "Image and prop planning provider:",
            ["openai", "gemini"], 0, False
        )
        if not accepted:
            return

        thread = QThread(editor)
        worker = PropsWorker(path, description, provider, mode, max_props, categories)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(lambda result: editor.tool_status(
            f"Generated {len(result['props'])} props and {len(result.get('blueprints', []))} blueprints."
        ))
        worker.failed.connect(lambda message: QMessageBox.warning(
            editor, "Environment generation failed", message
        ))
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(lambda: self._release_thread(thread))
        self._threads.append(thread)
        thread.start()

    def construct(self, editor):
        from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox
        environment_path, _ = QFileDialog.getOpenFileName(
            editor, "Choose environment.json", "", "Environment manifest (environment.json)"
        )
        if not environment_path:
            return
        blueprint_path, _ = QFileDialog.getOpenFileName(
            editor, "Choose blueprints.json", str(Path(environment_path).parent),
            "Blueprint catalog (blueprints.json)"
        )
        if not blueprint_path:
            return
        inventory_path, _ = QFileDialog.getOpenFileName(
            editor, "Choose inventory.json", str(Path(environment_path).parent),
            "Inventory file (inventory.json)"
        )
        if not inventory_path:
            return
        try:
            catalog = json.loads(Path(blueprint_path).read_text(encoding="utf-8"))
            blueprints = catalog.get("blueprints", [])
            if not blueprints:
                raise ValueError("No blueprints found in the selected catalog.")
            labels = [item.get("name", item.get("id", "Unnamed")) + " [" + item.get("id", "") + "]"
                      for item in blueprints]
            selected, accepted = QInputDialog.getItem(
                editor, "Choose building plan", "Blueprint:", labels, 0, False
            )
            if not accepted:
                return
            from rig2d.construction import (
                apply_blueprint_to_environment, blueprint_from_dict,
            )
            blueprint = blueprint_from_dict(blueprints[labels.index(selected)])
            result = apply_blueprint_to_environment(
                environment_path, blueprint, inventory_path
            )
            editor.tool_status(
                "Built " + str(len(result["built_props"])) +
                " parts for " + blueprint.name + "."
            )
        except Exception as exc:
            QMessageBox.warning(editor, "Blueprint construction failed", str(exc))

    def _release_thread(self, thread):
        if thread in self._threads:
            self._threads.remove(thread)
        thread.deleteLater()

    def stop(self):
        for thread in tuple(self._threads):
            if thread.isRunning():
                thread.quit()
                thread.wait(2000)


def create_addon():
    return EnvironmentPropsAddon()
