"""Herramientas estrictamente locales; nunca invocan un shell."""

import hashlib
from pathlib import Path
from mosi_app import PROTECTED_ROOTS
from PyQt6.QtWidgets import QFileDialog, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget


def public_file(path):
    resolved = Path(path).resolve()
    # Always protect the private CORE repo, even in PUBLIC edition
    private_core = Path("/home/kali/mosi").resolve()
    if resolved.is_relative_to(private_core):
        raise ValueError("El CORE privado está protegido; seleccione un archivo público de prueba.")
    if any(resolved.is_relative_to(root) for root in PROTECTED_ROOTS):
        raise ValueError("El CORE privado está protegido; seleccione un archivo público de prueba.")
    return resolved


class LocalToolsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("HERRAMIENTAS LOCALES · sin shell ni conexiones"))
        self.hash_btn = QPushButton("SHA-256 DE ARCHIVO")
        self.hash_btn.clicked.connect(self._hash)
        layout.addWidget(self.hash_btn)
        self.logs_btn = QPushButton("INSPECCIONAR TXT / MD / LOG (recuento real)")
        self.logs_btn.clicked.connect(self._inspect)
        layout.addWidget(self.logs_btn)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)

    def _hash(self):
        path, _ = QFileDialog.getOpenFileName(self, "SHA-256 · archivo público")
        if path:
            try:
                p = public_file(path)
                with p.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                self.output.setPlainText(f"{p.name}\nSHA-256: {digest}")
            except (OSError, ValueError) as error:
                self.output.setPlainText(str(error))

    def _inspect(self):
        path, _ = QFileDialog.getOpenFileName(self, "Inspeccionar texto", "", "Texto (*.txt *.md *.log)")
        if path:
            try:
                text = public_file(path).read_text(encoding="utf-8")
                lines = text.splitlines()
                errors = sum("ERROR" in line.upper() or "CRITICAL" in line.upper() for line in lines)
                self.output.setPlainText(f"Líneas: {len(lines)}\nLíneas ERROR/CRITICAL: {errors}\n\n{text}")
            except (OSError, ValueError) as error:
                self.output.setPlainText(str(error))
