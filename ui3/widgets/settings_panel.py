"""Preferencias públicas locales, sin perfiles ni secretos del CORE."""

from PyQt6.QtWidgets import QCheckBox, QDoubleSpinBox, QFormLayout, QLabel, QWidget


class SettingsPanel(QWidget):
    def __init__(self, settings, composer, parent=None):
        super().__init__(parent)
        self.settings = settings
        form = QFormLayout(self)
        form.addRow(QLabel("CONFIGURACIÓN LOCAL · cambios guardados automáticamente"))
        self.enter_sends = QCheckBox("Enter envía; Shift+Enter inserta una línea")
        self.enter_sends.setChecked(settings.value("enter_sends", True, type=bool))
        composer.set_enter_sends(self.enter_sends.isChecked())
        self.enter_sends.toggled.connect(composer.set_enter_sends)
        self.enter_sends.toggled.connect(lambda v: settings.setValue("enter_sends", v))
        form.addRow(self.enter_sends)
        self.intro = QDoubleSpinBox()
        self.intro.setRange(0, 15)
        self.intro.setSuffix(" s")
        self.intro.setValue(float(settings.value("intro_duration", 7)))
        self.intro.valueChanged.connect(lambda v: settings.setValue("intro_duration", v))
        form.addRow("Introducción (próximo inicio)", self.intro)
        form.addRow(QLabel("Ctrl+1/2/3: modos · Ctrl+B: menú · Ctrl+I: inspector · F11: pantalla completa"))
        pending = QLabel("NVIDIA requiere MANUAL, credencial propia y Guardian antes de red.\n"
                         "OpenCode bloqueado por aislamiento; AUTO/COUNCIL deshabilitados.\n"
                         "Sin contexto automático de memoria/Knowledge ni comandos de sistema.")
        pending.setWordWrap(True)
        form.addRow(pending)
