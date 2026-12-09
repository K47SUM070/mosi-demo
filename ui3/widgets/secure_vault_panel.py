"""Panel Secure Vault MOSI 4.0 PUBLIC PREVIEW — Credenciales temporales en memoria."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QVBoxLayout,
    QWidget, QFormLayout, QSpinBox,
)

from mosi_security.vault import vault, list_stored_providers, get_api_key, store_api_key, delete_api_key
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import TechPanel, label


class SessionVaultDialog(QDialog):
    """Diálogo para desbloquear vault de sesión (solo en memoria)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("DESBLOQUEAR VAULT DE SESIÓN")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.password = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        layout.addWidget(label("VAULT DE SESIÓN — SOLO MEMORIA", RED, 9, bold=True))

        desc = QLabel(
            "PUBLIC PREVIEW: Las credenciales se almacenan SOLO en memoria durante la sesión.\n"
            "No hay almacenamiento persistente en disco.\n"
            "Introduce una contraseña de sesión para proteger las claves en memoria."
        )
        desc.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: transparent;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        form = QFormLayout()
        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd.setPlaceholderText("Contraseña de sesión (mín. 8 caracteres)")
        form.addRow("Contraseña:", self.pwd)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        pwd = self.pwd.text()
        if not pwd:
            QMessageBox.warning(self, "Error", "Introduce una contraseña de sesión.")
            return
        if len(pwd) < 8:
            QMessageBox.warning(self, "Error", "La contraseña debe tener al menos 8 caracteres.")
            return
        self.password = pwd
        self.accept()


class AddCredentialDialog(QDialog):
    """Diálogo para añadir API key."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AÑADIR API KEY")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.provider = None
        self.api_key = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        layout.addWidget(label("AÑADIR CREDENCIAL DE SESIÓN", CYAN, 9, bold=True))

        desc = QLabel(
            "La credencial se guardará SOLO en memoria durante esta sesión.\n"
            "Se perderá al cerrar MOSI o bloquear el vault."
        )
        desc.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: transparent;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        form = QFormLayout()
        self.provider_combo = QLineEdit()
        self.provider_combo.setPlaceholderText("Proveedor (ej: nvidia, openai, anthropic)")
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setPlaceholderText("API Key")
        form.addRow("Proveedor:", self.provider_combo)
        form.addRow("API Key:", self.api_key_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        provider = self.provider_combo.text().strip().lower()
        api_key = self.api_key_edit.text().strip()
        if not provider or not api_key:
            QMessageBox.warning(self, "Error", "Completa ambos campos.")
            return
        self.provider = provider
        self.api_key = api_key
        self.accept()


class SecureVaultPanel(QWidget):
    """Panel de gestión del Secure Vault (modo sesión, solo memoria)."""

    vault_status_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Header con estado
        header = QHBoxLayout()
        header.addWidget(label("SECURE VAULT — SESIÓN", RED, 9, bold=True))
        header.addStretch(1)
        self.status_label = QLabel("BLOQUEADO")
        self.status_label.setStyleSheet(f"color: {RED}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; font-weight: bold;")
        header.addWidget(self.status_label)
        layout.addLayout(header)

        # Descripción
        desc = QLabel(
            "PUBLIC PREVIEW 4.0: Almacenamiento en memoria (RAM) durante la sesión.\n"
            "NO hay almacenamiento persistente en disco (vault.enc deshabilitado).\n"
            "Fernet: AES-128-CBC + HMAC-SHA256. PBKDF2-SHA256: 600k iteraciones.\n"
            "Las credenciales se pierden al cerrar MOSI o bloquear el vault."
        )
        desc.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: transparent;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Acciones principales
        actions = QVBoxLayout()
        actions.setSpacing(6)

        self.unlock_btn = QPushButton("DESBLOQUEAR VAULT DE SESIÓN")
        self.unlock_btn.setStyleSheet(f"background: {GREEN}; border: 1px solid {GREEN}; color: {BG}; padding: 6px; font-weight: bold;")
        self.unlock_btn.clicked.connect(self._unlock_vault)
        actions.addWidget(self.unlock_btn)

        self.lock_btn = QPushButton("BLOQUEAR VAULT")
        self.lock_btn.setEnabled(False)
        self.lock_btn.clicked.connect(self._lock_vault)
        actions.addWidget(self.lock_btn)

        layout.addLayout(actions)

        auto_lock = QHBoxLayout()
        auto_lock.addWidget(QLabel("Autobloqueo (segundos; 0 = desactivado):"))
        self.auto_lock = QSpinBox()
        self.auto_lock.setRange(0, 86400)
        self.auto_lock.setValue(vault.auto_lock_seconds)
        self.auto_lock.valueChanged.connect(lambda value: setattr(vault, "auto_lock_seconds", value))
        auto_lock.addWidget(self.auto_lock)
        layout.addLayout(auto_lock)

        # Separador
        sep = QWidget()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {BORDER_SOFT};")
        layout.addWidget(sep)

        # Gestión de credenciales
        creds_header = QHBoxLayout()
        creds_header.addWidget(label("CREDENCIALES DE SESIÓN", CYAN, 8, bold=True))
        creds_header.addStretch(1)
        layout.addLayout(creds_header)

        self.creds_list = QListWidget()
        self.creds_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}")
        self.creds_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.creds_list.customContextMenuRequested.connect(self._show_creds_menu)
        layout.addWidget(self.creds_list, 1)

        # Botones de credenciales
        creds_btns = QHBoxLayout()
        add_cred_btn = QPushButton("AÑADIR API KEY")
        add_cred_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 10px;")
        add_cred_btn.clicked.connect(self._add_credential)
        creds_btns.addWidget(add_cred_btn)

        layout.addLayout(creds_btns)

        # Nota importante
        note = QLabel(
            "⚠ NOTA: OpenCode no requiere API key. NVIDIA NIM requiere tu propia API key.\n"
            "Las claves aquí son SOLO para esta sesión. No se guardan al cerrar."
        )
        note.setStyleSheet(f"color: {AMBER}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: transparent;")
        note.setWordWrap(True)
        layout.addWidget(note)

        self._update_ui()
        self.lock_timer = QTimer(self)
        self.lock_timer.timeout.connect(self._update_ui)
        self.lock_timer.start(1000)

    def _update_ui(self):
        locked = vault.is_locked()
        self.unlock_btn.setEnabled(locked)
        self.lock_btn.setEnabled(not locked)
        self.creds_list.setEnabled(not locked)
        self.status_label.setText("DESBLOQUEADO" if not locked else "BLOQUEADO")
        self.status_label.setStyleSheet(f"color: {GREEN if not locked else RED}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; font-weight: bold;")

        self.creds_list.clear()
        if not locked:
            try:
                providers = list_stored_providers()
            except Exception:
                return
            for p in providers:
                item = QListWidgetItem(f"🔑 {p}")
                item.setToolTip(f"API key para {p} (solo sesión)")
                self.creds_list.addItem(item)
        self.vault_status_changed.emit(not locked)

    def _unlock_vault(self):
        dialog = SessionVaultDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                vault.unlock_session(dialog.password)
                QMessageBox.information(self, "Éxito", "Vault de sesión desbloqueado.\nLas credenciales se almacenan en memoria hasta bloqueo o cierre.")
                self._update_ui()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo desbloquear: {e}")

    def _lock_vault(self):
        vault.lock_vault()
        QMessageBox.information(self, "Bloqueado", "Vault de sesión bloqueado.\nCredenciales en memoria eliminadas.")
        self._update_ui()

    def _add_credential(self):
        dialog = AddCredentialDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                store_api_key(dialog.provider, dialog.api_key)
                QMessageBox.information(self, "Guardado", f"API key para '{dialog.provider}' guardada en memoria de sesión.")
                self._update_ui()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar: {e}")

    def _show_creds_menu(self, pos):
        item = self.creds_list.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        delete_action = menu.addAction("ELIMINAR")
        action = menu.exec(self.creds_list.mapToGlobal(pos))
        if action == delete_action:
            provider = item.text().replace("🔑 ", "")
            if QMessageBox.question(self, "Eliminar", f"¿Eliminar API key para '{provider}' de la sesión?") == QMessageBox.StandardButton.Yes:
                try:
                    delete_api_key(provider)
                    self._update_ui()
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"No se pudo eliminar: {e}")