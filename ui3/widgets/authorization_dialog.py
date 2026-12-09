"""Human-only consent UI. AI/document content has no decision callback."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel,
                            QPlainTextEdit, QPushButton, QVBoxLayout)


class AuthorizationDialog(QDialog):
    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.decision = "cancel"
        self.setWindowTitle("GUARDIAN PUBLIC · autorización concreta")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.resize(660, 480)
        layout = QVBoxLayout(self)
        details = QLabel(
            f"Solicitud: {operation.request_id}\nProveedor: {operation.provider} / {operation.provider_id}\n"
            f"Modelo: {operation.model or 'N/D · descubrimiento'}\n"
            f"Destino: {operation.destination}\n"
            f"Operación: {operation.action} · Modalidad: {operation.modality}\n"
            f"Costo: {operation.cost} · Límite salida: {operation.max_tokens or 'no aplica'}\n"
            f"Archivos/contexto adicional: {', '.join(operation.context) or 'ninguno'}\n"
            "Expira en 5 minutos. No autoriza herramientas, shell ni escritura.\n"
            "Sesión: sólo este contenido/destino/modelo exactos; expira en 15 minutos.")
        details.setTextFormat(Qt.TextFormat.PlainText)
        details.setWordWrap(True)
        layout.addWidget(details)
        self.preview = QPlainTextEdit()
        self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.preview.setReadOnly(True)
        self.preview.setPlainText(operation.payload or "Sin prompt. Detección/catálogo y autenticación del proveedor indicado.")
        layout.addWidget(self.preview, 1)
        self.cost_confirmation = QCheckBox("Confirmo el posible costo/cuota de ESTA operación (no compra automática)")
        billable = operation.action == "completion" and operation.cost != "free"
        self.cost_confirmation.setVisible(billable)
        layout.addWidget(self.cost_confirmation)
        actions = QHBoxLayout()
        self.buttons = {}
        for decision, text in (("once", "AUTORIZAR UNA VEZ"), ("session", "SESIÓN LIMITADA"),
                               ("deny", "DENEGAR"), ("cancel", "CANCELAR")):
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, d=decision: self._choose(d))
            self.buttons[decision] = button
            actions.addWidget(button)
        self.buttons["cancel"].setDefault(True)
        layout.addLayout(actions)
        if billable:
            for decision in ("once", "session"):
                self.buttons[decision].setEnabled(False)
                self.cost_confirmation.toggled.connect(self.buttons[decision].setEnabled)

    def _choose(self, decision):
        self.decision = decision
        self.accept()
