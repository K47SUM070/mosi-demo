"""Reusable administrative panel; same widget survives dock/page/float moves."""
import json
from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                            QPushButton, QVBoxLayout, QWidget, QFileDialog, QApplication)
from mosi_control.registry import REGISTRY, ALIASES


class ControlConsole(QWidget):
    presentation = pyqtSignal(str)

    def __init__(self, controller, database, parent=None):
        super().__init__(parent)
        self.controller, self.database = controller, database
        self.entries = []
        try:
            stored = json.loads(database.get_setting("control_history", "[]"))
            self.history = [s for s in stored if isinstance(s, str) and s.removeprefix("/") in REGISTRY][-200:]
        except (ValueError, TypeError):
            self.history = []
        self.history_index = len(self.history)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        header = QHBoxLayout()
        header.addWidget(QLabel("MOSI CONTROL CENTER · NO ES UNA SHELL"))
        for text, mode in (("PANEL", "dock"), ("PÁGINA", "page"), ("FLOTAR", "float")):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, m=mode: self.presentation.emit(m))
            header.addWidget(button)
        layout.addLayout(header)
        self.engine_status = QLabel("Motor: IDLE · Guardian obligatorio")
        layout.addWidget(self.engine_status)
        controller.changed.connect(lambda s: self.engine_status.setText(
            f"{s['modality']} · {s['engine']} · Guardian pendientes: {s['guardian_pending']}"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar resultados/eventos locales")
        self.search.textChanged.connect(self.refresh_output)
        layout.addWidget(self.search)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.output, 1)
        row = QHBoxLayout()
        row.addWidget(QLabel("MOSI-DEMO ❯"))
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("/help · Tab completa · ↑/↓ historial sanitizado · F12")
        self.entry.installEventFilter(self)
        self.entry.returnPressed.connect(self.submit)
        row.addWidget(self.entry, 1)
        layout.addLayout(row)
        actions = QHBoxLayout()
        for text, callback in (("LIMPIAR", self.clear), ("COPIAR", self.copy), ("EXPORTAR", self.export)):
            button = QPushButton(text)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)
        controller.result_ready.connect(self.render)
        self._completion_prefix = None
        self._completion_index = -1

    def submit(self):
        raw = self.entry.text()
        self.entry.clear()  # Never retain unvalidated credential-like arguments.
        result = self.controller.run(raw, "console")
        if result and result.safe_command:
            self.history.append(result.safe_command)
            self.history = self.history[-200:]
            self.history_index = len(self.history)
            self.database.set_setting("control_history", json.dumps(self.history))

    def render(self, result):
        self.entries.append(result.text())
        self.entries = self.entries[-200:]
        self.refresh_output()

    def refresh_output(self):
        query = self.search.text().casefold()
        self.output.setPlainText("\n\n".join(s for s in self.entries if query in s.casefold()))
        self.output.verticalScrollBar().setValue(self.output.verticalScrollBar().maximum())

    def eventFilter(self, watched, event):
        if watched is self.entry and event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Tab:
                text = self.entry.text()
                if self._completion_prefix is None:
                    self._completion_prefix = text.lstrip("/").casefold()
                options = ["/" + name for name in sorted(ALIASES) if name.startswith(self._completion_prefix)]
                if options:
                    self._completion_index = (self._completion_index + 1) % len(options)
                    self.entry.setText(options[self._completion_index])
                return True
            self._completion_prefix, self._completion_index = None, -1
            if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                step = -1 if event.key() == Qt.Key.Key_Up else 1
                self.history_index = max(0, min(len(self.history), self.history_index + step))
                self.entry.setText(self.history[self.history_index] if self.history_index < len(self.history) else "")
                return True
        return super().eventFilter(watched, event)

    def clear(self):
        self.entries.clear()
        self.output.clear()

    def copy(self):
        QApplication.clipboard().setText(self.output.toPlainText())

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar control sanitizado", "", "Texto (*.txt)")
        if path:
            from ui3.widgets.tools_panel import public_file
            try:
                public_file(path).write_text(self.output.toPlainText(), encoding="utf-8")
            except (ValueError, OSError):
                self.output.appendPlainText("[ERROR] Exportación rechazada; revise destino permitido.")
