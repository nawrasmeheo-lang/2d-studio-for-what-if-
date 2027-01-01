"""Environment props addon: AI-generated tools, furniture, kitchenware and architecture."""
from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtWidgets import QFileDialog, QGroupBox, QLabel, QMessageBox, QInputDialog, QVBoxLayout

from rig2d.addon_contributions import Contribution


class PropsWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, path, description, provider):
        super().__init__()
        self.path = path
        self.description = description
        self.provider = provider

    def run(self):
        try:
            from rig2d.environment_props import generate_environment_props
            result = generate_environment_props(
                self.path, self.description, provider=self.provider, resume=True
            )
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class EnvironmentPropsAddon:
    def __init__(self):
        self._threads = []

    def start(self, context):
        context.services["contribute"](Contribution(
            "ui.panel", "environment-props.library", "Environment Props",
            self.create_panel,
            metadata={"description": "AI-generated environment objects and set dressing"},
        ))
        context.services["contribute"](Contribution(
            "tool", "environment-props.generate", "AI: Populate environment with props",
            self.generate,
        ))

    @staticmethod
    def create_panel(parent):
        group = QGroupBox("ENVIRONMENT PROPS — AI SET DRESSING")
        layout = QVBoxLayout(group)
        info = QLabel(
            "ولّد أغراضاً منفصلة ومرتبة داخل البيئة: أسلحة وأدوات، أثاث، أدوات مطبخ، "
            "أبواب ونوافذ ومواد بناء، وزينة ونباتات. تُحفظ كطبقات PNG شفافة مستقلة "
            "مع مواضع وعمق، ويمكن إعادة تشغيل التوليد دون إعادة إنشاء الطبقات السليمة."
        )
        info.setWordWrap(True)
        layout.addWidget(info)
        categories = QLabel(
            "Weapons & tools · Furniture · Kitchen · Architecture · Decoration · Nature"
        )
        categories.setWordWrap(True)
        layout.addWidget(categories)
        return group

    def generate(self, editor):
        path, _ = QFileDialog.getOpenFileName(
            editor, "Choose environment.json", "", "Environment manifest (environment.json)"
        )
        if not path:
            return
        description, accepted = QInputDialog.getMultiLineText(
            editor, "Scene context",
            "Describe this location and what is happening here:",
            "A lived-in place with objects that fit the story and leave clear space for character action."
        )
        if not accepted or not description.strip():
            return
        provider, accepted = QInputDialog.getItem(
            editor, "AI provider", "Image and prop planning provider:", ["openai", "gemini"], 0, False
        )
        if not accepted:
            return

        thread = QThread(editor)
        worker = PropsWorker(path, description, provider)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(lambda result: editor.tool_status(
            f"Generated {len(result['props'])} environment props."
        ))
        worker.failed.connect(lambda message: QMessageBox.warning(
            editor, "Environment props generation failed", message
        ))
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(lambda: self._release_thread(thread))
        self._threads.append(thread)
        thread.start()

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
