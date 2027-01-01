"""Sample addon contributing a panel, command, and tool."""
from rig2d.addon_contributions import Contribution


class ExampleAddon:
    def start(self, context):
        contribute = context.services["contribute"]
        contribute(Contribution(
            "ui.panel", "example.about", "Example extension",
            self.create_panel,
            metadata={"description": "Demonstrates an addon-provided panel"},
        ))
        contribute(Contribution(
            "ui.command", "example.hello", "Say hello",
            self.say_hello,
        ))
        contribute(Contribution(
            "tool", "example.inspect", "Inspect workspace",
            self.inspect_workspace,
        ))

    @staticmethod
    def create_panel(parent):
        from PySide6.QtWidgets import QGroupBox, QLabel, QVBoxLayout
        panel = QGroupBox("Example extension")
        layout = QVBoxLayout(panel)
        label = QLabel("This panel was registered by an addon. Add your own panels, tools, and engines.")
        label.setWordWrap(True)
        layout.addWidget(label)
        return panel

    @staticmethod
    def say_hello(editor):
        editor.tool_status("Hello from the example addon.")

    @staticmethod
    def inspect_workspace(editor):
        engine = editor.render_engine.report().get("engine", "unknown")
        editor.tool_status("Active render engine: " + str(engine))

    def stop(self):
        pass


def create_addon():
    return ExampleAddon()
