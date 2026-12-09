"""Visible pointer reproduction; isolated HOME, no real provider traffic."""
import os
from pathlib import Path
import sys
import tempfile
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
home = Path(tempfile.mkdtemp(prefix="mosi34-selector-"))
os.environ.update(HOME=str(home), XDG_DATA_HOME=str(home / "data"),
                  XDG_CONFIG_HOME=str(home / "config"), QT_QPA_PLATFORM="xcb")

def guard(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system"):
        raise AssertionError("External I/O forbidden")
    if event in ("open", "sqlite3.connect") and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(Path("/home/kali/mosi")):
            raise AssertionError("Protected original")
        if event == "sqlite3.connect" and not path.is_relative_to(home):
            raise AssertionError("Non-isolated SQLite")
sys.addaudithook(guard)

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from run_demo_v2 import Window
from ui3.theme import apply_theme

app = QApplication([])
apply_theme(app)
w = Window("workspace", 0)
w.resize(1280, 680)
w.show()
w.navigate("modelos")
QTest.qWait(200)
combo = w.ai_center.modality_combo
signals = []
combo.activated.connect(lambda i: signals.append(["activated", i]))
combo.currentIndexChanged.connect(lambda i: signals.append(["changed", i]))
QTest.mouseClick(combo, Qt.MouseButton.LeftButton, pos=combo.rect().center())
QTest.qWait(150)
view = combo.view()
index = combo.model().index(combo.findData("manual"), 0)
rect = view.visualRect(index)
result = {"popup_visible": view.isVisible(), "combo_width": combo.width(),
          "manual_item": [rect.x(), rect.y(), rect.width(), rect.height()],
          "flags": [str(combo.model().index(i, 0).flags()) for i in range(combo.count())]}
QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
QTest.qWait(100)
result.update(selected=combo.currentData(), router=w.router.modality.value,
              footer=w.ai_status.text(), signals=signals)
combo.setFocus()
QTest.keyClick(combo, Qt.Key.Key_Down)
QTest.keyClick(combo, Qt.Key.Key_Down)
QTest.qWait(50)
result["keyboard"] = combo.currentData()
w.close()
print(json.dumps(result, indent=2))
