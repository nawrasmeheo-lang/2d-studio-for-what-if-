"""Headless startup smoke test for the packaged Windows desktop application."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# When executed as a file, Python puts packaging/ rather than the repository
# root on sys.path. Add the project root so the top-level main.py is importable.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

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
