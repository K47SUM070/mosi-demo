from dataclasses import asdict
import json
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                            QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                            QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSpinBox,
                            QVBoxLayout, QWidget)
from mosi_control.profiles import Profile, ProfileStore
from mosi_control.result import CommandResult
from ui3.widgets.tools_panel import public_file
from ui3.widgets.selectors import ReliableComboBox as QComboBox


class ProfileEditor(QDialog):
    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.setWindowTitle("Profile Manager · preferencias, no permisos")
        self.resize(650, 570)
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        self.fields = {}
        for key in ("name", "objective", "language", "style", "provider", "model"):
            edit = QLineEdit(getattr(profile, key))
            self.fields[key] = edit
            form.addRow(key, edit)
        self.instructions = QPlainTextEdit(profile.instructions)
        self.instructions.setMaximumHeight(120)
        form.addRow("Instrucciones (datos; no autorizan acciones)", self.instructions)
        self.choices = {}
        for key, values in (("modality", ("demo_offline", "manual", "free_only")),
                            ("tools", ("none", "local-safe")),
                            ("context_policy", ("conversation_only", "explicit_only")),
                            ("privacy", ("standard", "local_only"))):
            combo = QComboBox()
            combo.addItems(values)
            combo.setCurrentText(getattr(profile, key))
            self.choices[key] = combo
            form.addRow(key, combo)
        self.tokens = QSpinBox()
        self.tokens.setRange(1, 4096)
        self.tokens.setValue(profile.max_tokens)
        form.addRow("Máximo salida (techo de aplicación)", self.tokens)
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        try:
            data = asdict(self.profile)
            data.update({key: edit.text() for key, edit in self.fields.items()})
            data.update({key: edit.currentText() for key, edit in self.choices.items()})
            data.update(instructions=self.instructions.toPlainText(), max_tokens=self.tokens.value())
            self.profile = Profile(**data).validate()
            self.accept()
        except ValueError as error:
            QMessageBox.warning(self, "Perfil", str(error))


class ProfileManager(QWidget):
    def __init__(self, control, database, parent=None):
        super().__init__(parent)
        self.control, self.store = control, ProfileStore(database)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("PERFILES / ESPECIALISTAS · nunca anulan Guardian"))
        self.show_archived = QCheckBox("Mostrar archivados")
        self.show_archived.toggled.connect(self.refresh)
        layout.addWidget(self.show_archived)
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)
        self.detail = QLabel("Elija perfil. No se envía memoria/Knowledge automáticamente.")
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        self.list_widget.currentTextChanged.connect(self.describe)
        for actions in ((("CREAR", self.new), ("EDITAR", self.edit), ("DUPLICAR", self.duplicate)),
                        (("SELECCIONAR", self.select_current), ("ARCHIVAR / REACTIVAR", self.archive)),
                        (("IMPORTAR", self.import_file), ("EXPORTAR", self.export_file), ("RESTAURAR PREDETERMINADOS", self.reset))):
            row = QHBoxLayout()
            for text, callback in actions:
                button = QPushButton(text)
                button.clicked.connect(callback)
                row.addWidget(button)
            layout.addLayout(row)
        current = database.get_setting("active_profile", "public-default-0")
        try:
            profile = self.store.get(current)
        except ValueError:
            profile = self.store.get("public-default-0")
        self.apply_instructions(profile)
        self.refresh()

    def refresh(self):
        self.list_widget.clear()
        for p in self.store.list(self.show_archived.isChecked()):
            self.list_widget.addItem(p.name + (" [ARCHIVED]" if p.archived else ""))
            self.list_widget.item(self.list_widget.count() - 1).setData(Qt.ItemDataRole.UserRole, p.id)
        w = self.control.window
        if hasattr(w, "inspector"):
            combo = w.inspector.specialist_panel.combo
            combo.blockSignals(True)
            combo.clear()
            for p in self.store.list():
                combo.addItem(p.name, p.id)
            combo.blockSignals(False)

    def current(self):
        item = self.list_widget.currentItem()
        if not item:
            raise ValueError("Seleccione un perfil")
        return self.store.get(item.data(Qt.ItemDataRole.UserRole))

    def describe(self):
        try:
            p = self.current()
            self.detail.setText(f"{p.name} · {p.modality} · {p.max_tokens} tokens · {p.privacy}\n{p.objective}")
        except ValueError:
            pass

    def apply_instructions(self, p):
        w = self.control.window
        w._current_profile = p.name
        w._current_specialist = p.id
        w.controller.profile_instructions = p.system_text()
        w.controller.profile_privacy = p.privacy
        w.controller.context_policy = p.context_policy
        w.controller.max_tokens = p.max_tokens

    def select(self, value):
        p = self.store.get(value)
        if p.archived:
            return CommandResult("BLOCKED", "Perfil archivado; reactive antes de seleccionar")
        self.control.window._on_cancel()
        self.apply_instructions(p)
        self.store.db.set_setting("active_profile", p.id)
        mode = "demo_offline" if p.privacy == "local_only" else p.modality
        self.control.set_modality(mode)
        preferred = self.control.router.registry.get_provider_by_type(p.provider)
        if preferred:
            self.control.router.set_active_provider(preferred[0].config.id)
        if p.model:
            self.control.select_model(p.model)
        w = self.control.window
        w._current_specialist = p.id
        w.inspector.set_specialist(p.id)
        w._sync_ai_state()
        self.control.notify()
        return CommandResult("OK", "Perfil seleccionado; sin permisos adicionales ni I/O", {"profile": p.name, "mode": mode})

    def select_current(self):
        try:
            self.control.result_ready.emit(self.select(self.current().id))
        except ValueError:
            self.detail.setText("Seleccione un perfil válido")

    def edit_profile(self, profile):
        dialog = ProfileEditor(profile, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.store.save(dialog.profile)
            self.refresh()

    def new(self):
        self.edit_profile(Profile())

    def edit(self):
        try:
            self.edit_profile(self.current())
        except ValueError:
            self.detail.setText("Seleccione un perfil")

    def duplicate(self):
        try:
            self.store.duplicate(self.current().id)
            self.refresh()
        except ValueError:
            self.detail.setText("Seleccione un perfil")

    def archive(self):
        try:
            self.store.archive(self.current().id)
            self.refresh()
        except ValueError:
            self.detail.setText("Seleccione un perfil")

    def reset(self):
        if QMessageBox.question(self, "Restaurar", "¿Restaurar los 10 perfiles genéricos? No borra perfiles personalizados.") == QMessageBox.StandardButton.Yes:
            self.store.reset_defaults()
            self.refresh()

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importar perfil (no credenciales)", "", "JSON (*.json)")
        if path:
            try:
                self.store.import_json(public_file(path).read_text(encoding="utf-8"))
                self.refresh()
            except (ValueError, OSError):
                self.detail.setText("Importación inválida; no se aplicaron permisos")

    def export_file(self):
        try:
            p = self.current()
            path, _ = QFileDialog.getSaveFileName(self, "Exportar perfil; revise privacidad", "", "JSON (*.json)")
            if path:
                public_file(path).write_text(json.dumps(asdict(p), ensure_ascii=False, indent=2), encoding="utf-8")
        except (ValueError, OSError):
            self.detail.setText("Seleccione perfil y destino permitido")

    def command(self, name, args):
        w = self.control.window
        if name in ("profiles", "specialists", "team") and not args:
            w.navigate("especialistas")
            return CommandResult("INFO", "Perfiles genéricos", [p.name for p in self.store.list()])
        if args == ["current"]:
            return CommandResult("INFO", "Perfil actual", {"profile": w._current_profile})
        if len(args) >= 2 and args[0] == "select":
            return self.select(" ".join(args[1:]))
        if args == ["new"]:
            self.new()
        elif args == ["edit"]:
            self.edit_profile(self.store.get(self.store.db.get_setting("active_profile", "public-default-0")))
        elif args == ["reset"]:
            self.reset()
        else:
            raise ValueError()
        return CommandResult("INFO", "Gestor de perfiles")
