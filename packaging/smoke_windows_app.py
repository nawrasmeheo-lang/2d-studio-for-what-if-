"""Headless startup smoke test for the packaged Windows desktop application."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from main import Editor

app = QApplication.instance() or QApplication([])
window = Editor()
assert window.windowTitle().startswith("What If Studio")
assert window.render_engine_manager is not None
assert window.addon_runtime is not None
window.close()
app.processEvents()
print("Windows desktop editor initialization: OK")
