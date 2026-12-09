"""Punto de entrada de MOSI Classic Demo."""
import argparse
import os
import sys
from time import perf_counter

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenuBar,
                             QStackedWidget, QVBoxLayout, QWidget)

from demo_data.catalog import BANNER, Catalog, PAGES, command, reply
from platforms.metrics import sample, summary
from ui3.widgets.telemetry_panel import RightPanel
from ui3.theme import MUTED
from ui3.loading import LoadingScreen, STAGES
from ui3.theme import apply_theme
from ui3.widgets.chat import ChatHistory, Composer
from ui3.widgets.map import WorldMap
from ui3.widgets.mini_pau import MiniPau
from ui3.widgets.prompt_library import PromptLibraryDialog
from ui3.widgets.sidebar import Sidebar
from ui3.widgets.titlebar import TitleBar


class Window(QWidget):
    def __init__(self, mode):
        started = perf_counter()
        super().__init__()
        self.setWindowTitle("MOSI ASSIST 3.1.1 CLASSIC · " + BANNER)
        self.resize(1366, 733)
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 2, 4, 2)
        root.setSpacing(3)
        self.title = TitleBar()
        self.title.motor.set_text("OFFLINE")
        root.addWidget(self.title)
        root.addWidget(QLabel(BANNER))
        menu = QMenuBar()
        modules = menu.addMenu("Módulos")
        for key in PAGES:
            modules.addAction(key.capitalize(), lambda checked=False, k=key: self.navigate(k))
        modules.addAction("Terminal", lambda: self.navigate("terminal"))
        root.addWidget(menu)
        row = QHBoxLayout()
        root.addLayout(row, 1)
        self.sidebar = Sidebar()
        row.addWidget(self.sidebar)
        center = QVBoxLayout()
        row.addLayout(center, 3)
        self.stack = QStackedWidget()
        self.chat = ChatHistory()
        self.page = QLabel()
        self.page.setWordWrap(True)
        self.page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.chat)
        self.stack.addWidget(self.page)
        center.addWidget(self.stack, 1)
        self.composer = Composer()
        center.addWidget(self.composer)
        self.instrument = QWidget()
        right = QVBoxLayout(self.instrument)
        self.pau = MiniPau()
        self.map = WorldMap()
        right.addWidget(self.pau, 2)
        right.addWidget(self.map, 3)
        self.panel = RightPanel()
        row.addWidget(self.panel)
        self.panel.navigate.connect(self.navigate)
        self.panel.collapse.hide()
        self.cpu_history = []
        self.metrics = QLabel()
        right.addWidget(self.metrics)
        row.addWidget(self.instrument, 1)
        self.title.mode_changed.connect(self.set_mode)
        self.sidebar.navigate.connect(self.navigate)
        self.composer.send.clicked.connect(self.send)
        self.composer.prompts_requested.connect(self.library)
        submit = QAction(self)
        submit.setShortcuts([QKeySequence("Ctrl+Return"), QKeySequence("Ctrl+Enter")])
        submit.triggered.connect(self.send)
        self.addAction(submit)
        self.set_mode(mode)
        self.current = "inicio"
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.benchmark = f"Construcción de ventana: {(perf_counter()-started)*1000:.1f} ms."

    def refresh(self):
        values = sample()
        self.latest_metrics = values
        self.metrics.setText(summary(values))
        cpu = values.get("cpu_percent")
        if cpu is not None:
            self.cpu_history = (self.cpu_history + [cpu])[-30:]
            self.sidebar.set_activity(cpu)
        self.panel.update_telemetry(values, self.cpu_history, [], MUTED, "TEMP · N/D")
        if self.current in ("hardware", "disco"):
            self.navigate(self.current)

    def set_mode(self, mode):
        self.title.set_mode(mode)
        self.panel.setVisible(mode != "classic")
        self.panel.set_mode(mode)
        self.sidebar.set_collapsed(mode == "command")
        self.map.setVisible(mode != "workspace")
        self.pau.setVisible(mode != "command")

    def navigate(self, key):
        self.current = key
        self.sidebar.set_active(key)
        self.stack.setCurrentIndex(0 if key in ("terminal", "inicio") else 1)
        details = {"hardware": self.metrics.text(), "disco": self.metrics.text(),
                   "herramientas": PAGES["guardian"], "editor": PAGES["documentos"]}
        self.page.setText("DEMOSTRACIÓN · " + key.upper() + "\n\n" + PAGES.get(key, details.get(key, "")))

    def library(self):
        dialog = PromptLibraryDialog(Catalog(), self.composer, self)
        dialog.exec()

    def send(self):
        message = self.composer.text().strip()
        if not message:
            return
        self.composer.set_text("")
        key = command(message)
        if key == "exit":
            self.close()
            return
        self.navigate("terminal")
        if key == "clear":
            self.chat.clear()
            return
        self.chat.append_exchange("USUARIO", message)
        self.chat.append_exchange("MOSI · DEMOSTRACIÓN", reply(message, self.metrics.text(), self.benchmark))


def main():
    parser = argparse.ArgumentParser(description=BANNER)
    parser.add_argument("--mode", choices=("classic", "workspace", "command"), default="workspace")
    parser.add_argument("--intro", type=float, default=7, metavar="SECONDS")
    parser.add_argument("--smoke-test", action="store_true", help="Close after rendering the requested mode")
    args = parser.parse_args()
    if not 0 <= args.intro <= 15:
        parser.error("--intro admite 0 a 15 segundos")
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        os.environ.setdefault("QT_QPA_PLATFORMTHEME", "basic")
    app = QApplication(sys.argv[:1])
    apply_theme(app)
    started = perf_counter()
    boot = LoadingScreen(args.intro)
    boot.show()
    app.processEvents()
    window = Window(args.mode)
    def open_workspace():
        window.show()
        boot.complete()
        if args.smoke_test:
            QTimer.singleShot(300, window.close)
    boot.ready.connect(open_workspace)
    boot.set_telemetry(window.latest_metrics)
    for i, stage in enumerate(STAGES):
        boot.set_stage_result(i, True, stage)
    boot.mark_initialization_done((perf_counter() - started) * 1000)
    return app.exec()


if __name__ == "__main__":
    # Las clases legacy sólo permanecen para regresiones de compatibilidad.
    # Ejecutar este nombre histórico también abre la única aplicación actual.
    from run_demo_v2 import main as current_main
    sys.exit(current_main())
