import hashlib
import isolation
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QPA_PLATFORMTHEME"] = "basic"
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from run_demo import QApplication, Window, Catalog, PromptLibraryDialog, apply_theme
from demo_data.catalog import COMMANDS, PAGES, command, reply
from platforms.metrics import sample, summary

ROOT = Path(__file__).resolve().parents[1]
_legacy_guard_active = False

def guard(event, args):
    if not _legacy_guard_active:
        return
    if event in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen", "os.system", "sqlite3.connect"):
        raise AssertionError(event)
    if event == "open" and isinstance(args[0], (str, bytes)):
        name = os.fsdecode(args[0]).replace("\\", "/")
        if name.startswith("/home/kali/mosi/") or name.endswith((".db", ".sqlite")):
            raise AssertionError(name)

class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global _legacy_guard_active
        _legacy_guard_active = True
        sys.addaudithook(guard)
        cls.app = QApplication.instance() or QApplication([])
        apply_theme(cls.app)

    @classmethod
    def tearDownClass(cls):
        global _legacy_guard_active
        _legacy_guard_active = False

    def setUp(self):
        self.w = Window("workspace")
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.close)

    def test_commands(self):
        for key, alias in COMMANDS.items():
            self.assertEqual(command("/" + alias), key)
            self.assertEqual(command("/" + key), key)
            if key not in ("clear","exit"):
                self.assertTrue(reply("/" + key, "CPU N/D", "1 ms"))
        self.w.composer.set_text("/guardian")
        self.w.composer.send.click()
        self.assertIn("autorización humana", self.w.chat.plain_text())
        self.w.composer.edit.setFocus()
        self.w.composer.set_text("programación")
        QTest.keyClick(self.w.composer.edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
        self.assertIn("devuelve 15", self.w.chat.plain_text())
        for mode in ("classic","workspace","command"):
            self.w.set_mode(mode)
            self.assertIn("devuelve 15", self.w.chat.plain_text())
        for cmd in ("/limpiar","/salir"):
            self.w.composer.set_text(cmd)
            self.w.send()
        self.assertFalse(self.w.chat.plain_text())
        self.assertFalse(self.w.isVisible())

    def test_pages_and_library(self):
        for key in PAGES:
            self.w.navigate(key)
            self.assertIn(PAGES[key], self.w.page.text())
        d = PromptLibraryDialog(Catalog(), self.w.composer, self.w)
        d._insert_common(d.common_list.item(0))
        self.assertIn("análisis", self.w.composer.text())
        d.profile_list.setCurrentRow(0)
        d._load_profile()
        self.assertIn("SUPERPROMPT", self.w.composer.text())

    def test_assets_and_modes(self):
        for name, digest in {
            "master":"5fef2b202efa696998a64b8c8c2a898d8e5d40c0383a8a61da17dbe3e8951a82",
            "portrait":"2c3a18438d9b74e6fe2efca628b5a82502152a71f5294868e1cb4dff4a66e678",
        }.items():
            asset = ROOT / "ui3/assets" / f"mini_pau_{name}.png"
            self.assertEqual(hashlib.sha256(asset.read_bytes()).hexdigest(), digest)
        for mode in ("classic","workspace","command"):
            self.w.set_mode(mode)
            self.app.processEvents()
            shot = self.w.grab()
            self.assertFalse(shot.isNull())
            self.assertGreaterEqual(shot.width(), 1366)
            self.assertGreaterEqual(shot.height(), 733)
            self.assertEqual(shot.size(), self.w.size() * shot.devicePixelRatio())
            if os.environ.get("MOSI_DEMO_CAPTURES") == "1":
                self.assertTrue(shot.save(str(ROOT / "docs" / (mode + ".png"))))
        print(self.w.benchmark, flush=True)

    def test_metrics_missing(self):
        with patch("platforms.metrics.psutil", None):
            self.assertIn("N/D", summary(sample()))
