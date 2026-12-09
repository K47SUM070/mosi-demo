"""Connection Wizard — asistente interactivo guiado para conectar proveedores IA."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QProgressBar,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget, QCheckBox,
)

from mosi_security.vault import vault
from providers.base import ProviderConfig, ProviderStatus
from providers.router import AIRouter, Modality
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import TechPanel, label
from ui3.widgets.selectors import ReliableComboBox as QComboBox


class WizardPage(QWidget):
    """Página base del wizard."""
    
    def __init__(self, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        
        header = QVBoxLayout()
        header.addWidget(label(title, RED, 11, bold=True))
        header.addWidget(label(subtitle, MUTED, 8))
        layout.addLayout(header)
        
        self.content_layout = QVBoxLayout()
        self.content_layout.setSpacing(8)
        layout.addLayout(self.content_layout)
        layout.addStretch(1)
    
    def add_widget(self, widget):
        self.content_layout.addWidget(widget)
    
    def add_layout(self, layout):
        self.content_layout.addLayout(layout)
    
    def validate(self) -> tuple[bool, str]:
        """Validar página antes de avanzar. Retorna (válido, mensaje_error)."""
        return True, ""


class ProviderSelectionPage(WizardPage):
    """Paso 1: Elegir proveedor."""
    
    def __init__(self, router: AIRouter, parent=None):
        super().__init__("PROVEEDOR", "Seleccione el proveedor de IA a configurar", parent)
        self.router = router
        
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}")
        self.list_widget.setAlternatingRowColors(True)
        self.add_widget(self.list_widget)
        
        providers = [
            ("nvidia", "NVIDIA NIM", "Catálogo alojado · API Key propia · Free tier disponible", "nvidia"),
            ("opencode", "OPENCODE", "Detección oficial · Transporte bloqueado por aislamiento", "opencode"),
            ("ollama", "OLLAMA (LOCAL)", "Modelos locales vía Ollama · Loopback · Sin credenciales", "ollama"),
            ("openai", "OPENAI", "PENDIENTE · Requiere API Key propia", "openai"),
            ("anthropic", "ANTHROPIC CLAUDE", "PENDIENTE · Requiere API Key propia", "anthropic"),
        ]
        
        for pid, name, desc, icon in providers:
            item = QListWidgetItem(f"● {name}")
            item.setData(Qt.ItemDataRole.UserRole, pid)
            item.setToolTip(desc)
            self.list_widget.addItem(item)
        
        self.list_widget.setCurrentRow(0)
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        
        self._selected_provider = "nvidia"
    
    def _on_item_clicked(self, item):
        self._selected_provider = item.data(Qt.ItemDataRole.UserRole)
    
    def get_selected(self) -> str:
        return self._selected_provider
    
    def validate(self) -> tuple[bool, str]:
        return True, ""


class VaultUnlockPage(WizardPage):
    """Paso 2: Desbloquear Vault si el proveedor requiere credencial."""
    
    def __init__(self, provider_type: str, parent=None):
        super().__init__("CREDENCIAL", f"Desbloquee Secure Vault para acceder a la API Key de {provider_type.upper()}", parent)
        self.provider_type = provider_type
        
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.add_widget(self.status_label)
        
        self.unlock_btn = QPushButton("DESBLOQUEAR VAULT")
        self.unlock_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 8px; font-weight: bold;")
        self.unlock_btn.clicked.connect(self._unlock_vault)
        self.add_widget(self.unlock_btn)
        
        self.create_btn = QPushButton("CREAR VAULT NUEVO")
        self.create_btn.setStyleSheet(f"background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; padding: 8px;")
        self.create_btn.clicked.connect(self._create_vault)
        self.add_widget(self.create_btn)
        
        self.add_cred_btn = QPushButton("AÑADIR / REEMPLAZAR CREDENCIAL")
        self.add_cred_btn.setEnabled(False)
        self.add_cred_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 8px; font-weight: bold;")
        self.add_cred_btn.clicked.connect(self._add_credential)
        self.add_widget(self.add_cred_btn)
        
        self._update_status()
    
    def _update_status(self):
        if vault.is_locked():
            if vault.vault_exists():
                self.status_label.setText(f"Vault BLOQUEADO.\nDebe desbloquearlo para acceder a la credencial '{self.provider_type}'.")
            else:
                self.status_label.setText("No existe Vault.\nPuede crear uno nuevo o desbloquear uno existente.")
        else:
            stored = f"api_key:{self.provider_type}" in vault.list_secrets()
            if stored:
                self.status_label.setText(f"Vault DESBLOQUEADO.\nCredencial '{self.provider_type}' guardada (●●••••••).")
            else:
                self.status_label.setText(f"Vault DESBLOQUEADO.\nNo hay credencial guardada para '{self.provider_type}'.")
            self.add_cred_btn.setEnabled(True)
    
    def _unlock_vault(self):
        from PyQt6.QtWidgets import QInputDialog, QMessageBox
        pwd, ok = QInputDialog.getText(self, "Desbloquear Vault", "Contraseña maestra:", QLineEdit.EchoMode.Password)
        if not ok or not pwd:
            return
        try:
            vault.unlock_vault(pwd)
            QMessageBox.information(self, "Éxito", "Vault desbloqueado correctamente.")
            self._update_status()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Contraseña incorrecta: {e}")
    
    def _create_vault(self):
        from PyQt6.QtWidgets import QInputDialog, QMessageBox
        pwd, ok = QInputDialog.getText(self, "Crear Vault", "Contraseña maestra (mín. 8 chars):", QLineEdit.EchoMode.Password)
        if not ok or not pwd:
            return
        if len(pwd) < 8:
            QMessageBox.warning(self, "Error", "La contraseña debe tener al menos 8 caracteres.")
            return
        pwd2, ok = QInputDialog.getText(self, "Confirmar", "Repita la contraseña:", QLineEdit.EchoMode.Password)
        if not ok or pwd != pwd2:
            QMessageBox.warning(self, "Error", "Las contraseñas no coinciden.")
            return
        try:
            vault.create_vault(pwd)
            QMessageBox.information(self, "Éxito", "Vault creado correctamente.")
            self._update_status()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear vault: {e}")
    
    def _add_credential(self):
        from PyQt6.QtWidgets import QInputDialog, QMessageBox
        key, ok = QInputDialog.getText(self, f"Credencial {self.provider_type}", "API Key:", QLineEdit.EchoMode.Password)
        if not ok or not key.strip():
            return
        try:
            from mosi_security.vault import store_api_key
            store_api_key(self.provider_type, key.strip())
            QMessageBox.information(self, "Guardado", f"Credencial '{self.provider_type}' guardada.")
            self._update_status()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo guardar: {e}")
    
    def validate(self) -> tuple[bool, str]:
        if vault.is_locked():
            return False, "El Vault está bloqueado. Debe desbloquearlo para continuar."
        if f"api_key:{self.provider_type}" not in vault.list_secrets():
            return False, f"No hay credencial guardada para {self.provider_type}. Añádala antes de continuar."
        return True, ""


class ProviderConfigPage(WizardPage):
    """Paso 3: Configurar proveedor (endpoint, modelo, etc.)."""
    
    def __init__(self, provider_type: str, router: AIRouter, parent=None):
        super().__init__("CONFIGURACIÓN", f"Configure {provider_type.upper()} antes de conectar", parent)
        self.provider_type = provider_type
        self.router = router
        
        self.form = QFormLayout()
        self.form.setSpacing(8)
        self.add_layout(self.form)
        
        # Nombre
        self.name_edit = QLineEdit(provider_type.upper())
        self.form.addRow(label("Nombre:", MUTED, 8), self.name_edit)
        
        # Modelo
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        self.form.addRow(label("Modelo:", MUTED, 8), self.model_combo)
        
        # Base URL
        self.url_edit = QLineEdit()
        default_urls = {
            "nvidia": "https://integrate.api.nvidia.com/v1",
            "ollama": "http://localhost:11434",
            "openai": "https://api.openai.com/v1",
            "anthropic": "https://api.anthropic.com",
        }
        self.url_edit.setText(default_urls.get(provider_type, ""))
        self.form.addRow(label("Base URL:", MUTED, 8), self.url_edit)
        
        # Habilitado
        self.enabled_check = QPushButton("HABILITADO")
        self.enabled_check.setCheckable(True)
        self.enabled_check.setChecked(True)
        self.enabled_check.setStyleSheet(
            f"QPushButton {{ background: {GREEN}; border: 1px solid {GREEN}; color: {WHITE}; padding: 4px 8px; }}"
        )
        self.enabled_check.toggled.connect(self._on_enabled_toggled)
        self.form.addRow(label("Estado:", MUTED, 8), self.enabled_check)
        
        self.add_layout(self.form)
    
    def _on_enabled_toggled(self, checked: bool):
        self.enabled_check.setText("HABILITADO" if checked else "DESHABILITADO")
        self.enabled_check.setStyleSheet(
            f"QPushButton {{ background: {GREEN if checked else RED_DARK}; "
            f"border: 1px solid {GREEN if checked else RED}; color: {WHITE}; padding: 4px 8px; }}"
        )
    
    def get_config(self) -> dict:
        return {
            "name": self.name_edit.text().strip() or self.provider_type.upper(),
            "model": self.model_combo.currentData() or self.model_combo.currentText().strip(),
            "base_url": self.url_edit.text().strip(),
            "enabled": self.enabled_check.isChecked(),
        }
    
    def set_models(self, models: list[dict]):
        self.model_combo.clear()
        for m in models:
            self.model_combo.addItem(m.get("name", m.get("id", "")), m.get("id", ""))


class ConnectionWizard(QDialog):
    """Wizard principal de conexión — flujo guiado completo."""
    
    connection_ready = pyqtSignal(str, dict)  # provider_id, config
    
    def __init__(self, router: AIRouter, guardian, vault_ref, parent=None):
        super().__init__(parent)
        self.router = router
        self.guardian = guardian
        self.vault_ref = vault_ref
        
        self.setWindowTitle("CONNECTION WIZARD — Configuración guiada")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.resize(580, 480)
        
        self.current_step = 0
        self.provider_type = "nvidia"
        self.provider_config = None
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header con progreso
        header = QWidget()
        header.setFixedHeight(60)
        header.setStyleSheet(f"background: {BG}; border-bottom: 1px solid {BORDER};")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(16, 8, 16, 8)
        
        self.progress_label = QLabel()
        self.progress_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 8pt;")
        header_layout.addWidget(self.progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 4)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{ background: {BG_DEEP}; border: 1px solid {BORDER_SOFT}; }}
            QProgressBar::chunk {{ background: {RED}; }}
        """)
        header_layout.addWidget(self.progress_bar)
        
        layout.addWidget(header)
        
        # Stack de páginas
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        
        # Crear páginas
        self.page_provider = ProviderSelectionPage(router)
        self.page_vault = VaultUnlockPage("nvidia")
        self.page_config = ProviderConfigPage("nvidia", router)
        
        self.stack.addWidget(self.page_provider)
        self.stack.addWidget(self.page_vault)
        self.stack.addWidget(self.page_config)
        
        # Botones de navegación
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(12, 8, 12, 12)
        
        self.btn_back = QPushButton("ATRÁS")
        self.btn_back.clicked.connect(self._go_back)
        btn_layout.addWidget(self.btn_back)
        
        btn_layout.addStretch(1)
        
        self.btn_next = QPushButton("SIGUIENTE")
        self.btn_next.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 6px 24px; font-weight: bold;")
        self.btn_next.clicked.connect(self._go_next)
        btn_layout.addWidget(self.btn_next)
        
        self.btn_finish = QPushButton("CONECTAR")
        self.btn_finish.setStyleSheet(f"background: {GREEN}; border: 1px solid {GREEN}; color: {BG}; padding: 6px 24px; font-weight: bold;")
        self.btn_finish.setVisible(False)
        self.btn_finish.clicked.connect(self._finish)
        btn_layout.addWidget(self.btn_finish)
        
        self.btn_cancel = QPushButton("CANCELAR")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)
        
        layout.addLayout(btn_layout)
        
        self._update_ui()
    
    def _update_ui(self):
        step_names = ["Proveedor", "Credencial", "Configuración"]
        self.progress_label.setText(f"Paso {self.current_step + 1}/3: {step_names[self.current_step]}")
        self.progress_bar.setValue(self.current_step)
        
        self.stack.setCurrentIndex(self.current_step)
        
        self.btn_back.setEnabled(self.current_step > 0)
        self.btn_next.setVisible(self.current_step < 2)
        self.btn_finish.setVisible(self.current_step == 2)
        
        if self.current_step == 0:
            self.btn_next.setText("SIGUIENTE")
        elif self.current_step == 1:
            self.btn_next.setText("SIGUIENTE")
    
    def _go_back(self):
        if self.current_step > 0:
            self.current_step -= 1
            self._update_ui()
    
    def _go_next(self):
        # Validar página actual
        pages = [self.page_provider, self.page_vault, self.page_config]
        valid, msg = pages[self.current_step].validate()
        if not valid:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Validación", msg)
            return
        
        if self.current_step == 0:
            self.provider_type = self.page_provider.get_selected()
            # Actualizar páginas siguientes
            self.page_vault = VaultUnlockPage(self.provider_type)
            self.stack.removeWidget(self.stack.widget(1))
            self.page_vault = VaultUnlockPage(self.provider_type)
            self.stack.insertWidget(1, self.page_vault)
            
            self.page_config = ProviderConfigPage(self.provider_type, self.router)
            self.stack.removeWidget(self.stack.widget(2))
            self.page_config = ProviderConfigPage(self.provider_type, self.router)
            self.stack.insertWidget(2, self.page_config)
        
        self.current_step += 1
        self._update_ui()
    
    def _finish(self):
        # Validar página final
        valid, msg = self.page_config.validate()
        if not valid:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Validación", msg)
            return
        
        # Guardar configuración del proveedor
        config = self.page_config.get_config()
        
        # Crear/actualizar proveedor en router
        provider_id = f"{self.provider_type}-1"
        existing = self.router.get_provider(provider_id)
        if not existing:
            config_obj = ProviderConfig(
                id=provider_id,
                name=config["name"],
                provider_type=self.provider_type,
                enabled=config["enabled"],
                base_url=config["base_url"],
                model=config["model"],
            )
            provider = self.router.add_provider(config_obj)
        else:
            existing.config.name = config["name"]
            existing.config.base_url = config["base_url"]
            existing.config.model = config["model"]
            existing.config.enabled = config["enabled"]
            provider = existing
        
        self.connection_ready.emit(provider.config.id, config)
        self.accept()


class ConnectionDiagnose(QWidget):
    """Panel de diagnóstico de conexión para AI Connection Center."""
    
    def __init__(self, router: AIRouter, vault_ref, parent=None):
        super().__init__(parent)
        self.router = router
        self.vault_ref = vault_ref
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        
        layout.addWidget(label("DIAGNÓSTICO DE CONEXIÓN", RED, 9, bold=True))
        
        self.status_text = QLabel()
        self.status_text.setStyleSheet(f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; background: {BG_DEEP}; padding: 10px; border: 1px solid {BORDER_SOFT};")
        self.status_text.setWordWrap(True)
        self.status_text.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.status_text, 1)
        
        btn_layout = QHBoxLayout()
        for text, handler in (("EJECUTAR DIAGNÓSTICO", self._run_diagnose),
                               ("ABRIR WIZARD", self._open_wizard),
                               ("REVOCAR PERMISOS", self._revoke_perms)):
            btn = QPushButton(text)
            btn.clicked.connect(handler)
            btn_layout.addWidget(btn)
        layout.addLayout(btn_layout)
        
        self.wizard = None
        self._run_diagnose()
    
    def _run_diagnose(self):
        lines = ["=== DIAGNÓSTICO DE CONEXIÓN ===", ""]
        
        for provider in self.router.registry.get_all_providers():
            lines.append(f"--- {provider.display_name} ({provider.provider_type}) ---")
            lines.append(f"  Estado: {provider.status.value}")
            lines.append(f"  Habilitado: {'Sí' if provider.config.enabled else 'No'}")
            lines.append(f"  Modelo: {provider.config.model or '—'}")
            lines.append(f"  Base URL: {provider.config.base_url or '—'}")
            
            if provider.provider_type in ("nvidia", "openai", "anthropic"):
                from mosi_security.vault import vault
                locked = vault.is_locked()
                stored = not locked and f"api_key:{provider.provider_type}" in vault.list_secrets()
                lines.append(f"  Vault: {'BLOQUEADO' if locked else 'DESBLOQUEADO'}")
                lines.append(f"  Credencial: {'●●•••••• guardada' if stored else 'NO GUARDADA'}")
                if locked:
                    lines.append(f"  ⚠ Vault bloqueado: desbloquee para usar credencial")
                elif not stored:
                    lines.append(f"  ⚠ Falta credencial: añádala en VAULT")
            
            lines.append("")
        
        lines += ["=== RECOMENDACIONES ==="]
        if self.router.modality.value == "demo_offline":
            lines.append("• Cambie a ONLINE en la barra superior para habilitar conexiones externas")
        else:
            for provider in self.router.registry.get_all_providers():
                if provider.provider_type in ("nvidia", "ollama") and provider.config.enabled:
                    if provider.status.value == "connected":
                        lines.append(f"• {provider.display_name}: listo para inferencia")
                    elif provider.config.enabled and provider.status.value != "connected":
                        lines.append(f"• {provider.display_name}: use CONECTAR / CATÁLOGO en MANUAL")
        
        self.status_text.setText("\n".join(lines))
    
    def _open_wizard(self):
        from mosi_security.guardian import guardian
        from mosi_security.vault import vault
        self.wizard = ConnectionWizard(self.router, guardian, vault_ref=vault)
        self.wizard.connection_ready.connect(self._on_wizard_ready)
        self.wizard.exec()
    
    def _on_wizard_ready(self, provider_id, config):
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Listo", f"Proveedor configurado: {config['name']}\n\nAhora seleccione modelo en la pestaña MODELOS y use CONECTAR / CATÁLOGO.")
        self._run_diagnose()
    
    def _revoke_perms(self):
        from mosi_security.guardian import guardian
        guardian.clear_session_allowances()
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Revocado", "Permisos de sesión eliminados. Nuevas operaciones requieren autorización.")
        self._run_diagnose()