# What If Studio Addon Development

What If Studio supports trusted local Python addons. Addons are discovered from immediate subdirectories of the repository/application's addons directory. Each addon folder contains addon.json and the Python entry file named by entry (default: plugin.py).

## Trust and compatibility

- Addons execute in the Studio process with the same operating-system permissions as the application. They are not sandboxed. Install only code you trust.
- The host currently supports addon API version 1.
- Discovery validates manifests and paths but does not execute addon code. Code is imported only when the addon is activated.
- Restart Studio after adding or changing an addon.
- A failed addon is reported and does not prevent the editor from starting with the built-in renderer fallback.

## Manifest

Example:

```json
{
  "id": "sample-tools",
  "version": "1.0.0",
  "api": 1,
  "requires": [],
  "provides": ["ui.panel", "ui.command", "tool", "render.engine"],
  "entry": "plugin.py"
}
```

The id must be unique and use lowercase letters, digits, dots, underscores, or hyphens. requires lists addon IDs. provides lists the contribution kinds or service capabilities the addon will publish. Every declared capability must be published during start or activation fails and its registrations are rolled back.

## Entry point

The entry file exports create_addon(), returning an object with start(context) and stop() methods. The context exposes a read-only services mapping. The host adds:
- context.services["contribute"](Contribution(...))
- context.services["publish"](capability, handler, version=1)
- context.services["call"](capability, ...)

Example panel:

```python
from rig2d.addon_contributions import Contribution

class SampleAddon:
    def start(self, context):
        context.services["contribute"](Contribution(
            "ui.panel", "sample.panel", "Sample panel", self.create_panel
        ))

    @staticmethod
    def create_panel(parent):
        from PySide6.QtWidgets import QGroupBox, QLabel, QVBoxLayout
        panel = QGroupBox("Sample panel")
        layout = QVBoxLayout(panel)
        layout.addWidget(QLabel("Added by an addon"))
        return panel

    def stop(self):
        pass

def create_addon():
    return SampleAddon()
```

## Contribution kinds

| Kind | Factory contract | Host behavior |
| --- | --- | --- |
| ui.panel | factory(parent) -> QWidget | Mounted in the right-side editor panel |
| ui.command | factory(editor) | Added as a command button |
| tool | factory(editor) | Added as a tool button |
| render.engine | factory() -> engine | Appears in the Rendering engine selector; engine must implement render_primitives(viewport, commands) and report() |
| animation.engine | factory() -> engine | Registered for future animation-engine host integration |
| audio.engine | factory() -> engine | Registered for future audio-engine host integration |

Use globally unique IDs for each kind, for example sample.panel or sample.renderer. The factory must be callable. Contribution metadata is descriptive and read-only after registration.

## Lifecycle

Contributions are registered during start(). The runtime checks that the addon publishes all capabilities declared in provides. If activation fails, the runtime stops the addon and revokes its services and contributions. Disabling an addon also revokes its registrations.

UI factories and actions run on the Qt GUI thread. Keep them short; use the existing TaskWorker pattern for long-running work. Do not block the editor while rendering or calling network APIs.

## Sample addons

- addons/example demonstrates a panel, command, and tool.
- addons/pro-render provides the built-in Pro Render engine through the same render.engine contribution contract used by third-party engines.
