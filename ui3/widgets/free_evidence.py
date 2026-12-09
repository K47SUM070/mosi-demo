"""No provider calls: explicit bounded attestation for one retrieved model."""
from PyQt6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFormLayout,
                            QLabel, QLineEdit, QMessageBox, QSpinBox)


class FreeEvidenceDialog(QDialog):
    def __init__(self, store, provider, model, parent=None):
        super().__init__(parent)
        self.store, self.provider, self.model_id = store, provider, model
        self.setWindowTitle("Evidencia de gratuidad · modelo/cuenta/sesión")
        form = QFormLayout(self)
        info = QLabel(f"{provider.provider_type} · {model}\n{provider.config.base_url}\n"
                      f"Referencia local no sensible: {provider.account_ref}\n"
                      "No es prueba automática del servidor ni gratuidad universal.\n"
                      "Cambiar credencial, reiniciar o caducar invalida su uso.")
        info.setWordWrap(True)
        form.addRow(info)
        self.source = QLineEdit("https://build.nvidia.com/")
        form.addRow("Fuente oficial de condiciones", self.source)
        self.rpm = QSpinBox()
        self.rpm.setRange(1, 100000)
        self.rpm.setValue(40)
        form.addRow("RPM confirmadas por usted para ESTA cuenta", self.rpm)
        self.minutes = QSpinBox()
        self.minutes.setRange(1, 1440)
        self.minutes.setValue(60)
        form.addRow("Caduca en minutos", self.minutes)
        self.confirmed = QCheckBox("Confirmo disponibilidad y costo cero de ESTE modelo en mi cuenta actual.")
        form.addRow(self.confirmed)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        self.confirmed.toggled.connect(buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled)
        buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(False)
        form.addRow(buttons)

    def save(self):
        try:
            self.store.record(self.provider, self.model_id, self.source.text(), self.rpm.value(),
                              self.minutes.value() * 60, self.confirmed.isChecked())
            self.accept()
        except ValueError as error:
            QMessageBox.warning(self, "Evidencia rechazada", str(error))
