"""AI Connection Center - Panel interactivo MODELOS IA - MOSI 3.2."""

from __future__ import annotations

import json
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QSplitter,
    QTabWidget, QVBoxLayout, QWidget, QCheckBox,
)

from providers import get_registry, Modality, AIRouter, ProviderRegistry
from providers.base import ProviderConfig, ProviderStatus
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import TechPanel, label
from mosi_data.database import db
from ui3.widgets.selectors import ReliableComboBox as QComboBox


class ProviderListItem(QListWidgetItem):
    def __init__(self, provider):
        super().__init__()
        self.provider = provider
        self._update_text()

    def _update_text(self):
        status_colors = {
            ProviderStatus.CONNECTED: GREEN,
            ProviderStatus.CONNECTING: AMBER,
            ProviderStatus.DISCONNECTED: MUTED,
            ProviderStatus.ERROR: RED,
            ProviderStatus.NOT_CONFIGURED: RED_DARK,
            ProviderStatus.RATE_LIMITED: AMBER,
            ProviderStatus.UNAUTHORIZED: RED,
        }
        color = status_colors.get(self.provider.status, WHITE)
        status_icon = {
            ProviderStatus.CONNECTED: "●",
            ProviderStatus.CONNECTING: "◐",
            ProviderStatus.DISCONNECTED: "○",
            ProviderStatus.ERROR: "✗",
            ProviderStatus.NOT_CONFIGURED: "⚠",
            ProviderStatus.RATE_LIMITED: "⚠",
            ProviderStatus.UNAUTHORIZED: "🔒",
        }.get(self.provider.status, "?")
        self.setText(f"{status_icon} {self.provider.display_name} ({self.provider.provider_type})")
        self.setForeground(qcolor(color))
        self.setToolTip(f"Modelo: {self.provider.config.model or '—'}\nEstado: {self.provider.status.value}")


class ProviderConfigDialog(QDialog):
    """Diálogo de configuración de proveedor."""

    def __init__(self, provider, parent=None):
        super().__init__(parent)
        self.provider = provider
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Header
        header = QHBoxLayout()
        header.addWidget(label(f"CONFIGURAR: {provider.display_name}", RED, 9, bold=True))
        header.addStretch(1)
        layout.addLayout(header)

        # Formulario
        form = QFormLayout()
        form.setSpacing(6)

        self.name_edit = QLineEdit(provider.config.name)
        form.addRow(label("Nombre:", MUTED, 8), self.name_edit)

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        models = provider.get_models()
        for m in models:
            self.model_combo.addItem(m.get("name", m.get("id", "")), m.get("id", ""))
        if provider.config.model:
            idx = self.model_combo.findData(provider.config.model)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
        form.addRow(label("Modelo:", MUTED, 8), self.model_combo)

        self.url_edit = QLineEdit(provider.config.base_url)
        self.url_edit.setPlaceholderText("http://localhost:11434 (Ollama) o endpoint API")
        form.addRow(label("Base URL:", MUTED, 8), self.url_edit)

        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setPlaceholderText("API Key (se guarda en Secure Vault)")
        from mosi_security.vault import vault
        unlocked = not vault.is_locked()
        self.api_key_edit.setEnabled(unlocked)
        stored = unlocked and f"api_key:{provider.provider_type}" in vault.list_secrets()
        self.api_key_edit.setPlaceholderText("•••••••• guardada; escribir reemplaza" if stored else
                                            "Añadir clave propia" if unlocked else "Desbloquee Vault desde CREDENCIALES / VAULT")
        if provider.provider_type in ("nvidia", "openai", "anthropic"):
            form.addRow(label("API Key:", MUTED, 8), self.api_key_edit)

        self.enabled_check = QPushButton("HABILITADO" if provider.config.enabled else "DESHABILITADO")
        self.enabled_check.setCheckable(True)
        self.enabled_check.setChecked(provider.config.enabled)
        self.enabled_check.setStyleSheet(
            f"QPushButton {{ background: {GREEN if provider.config.enabled else RED_DARK}; "
            f"border: 1px solid {GREEN if provider.config.enabled else RED}; color: {WHITE}; padding: 4px 8px; }}"
        )
        self.enabled_check.toggled.connect(self._on_enabled_toggled)
        form.addRow(label("Estado:", MUTED, 8), self.enabled_check)

        layout.addLayout(form)

        # Info de límites
        if provider.config.known_limits:
            limits_text = "\n".join(f"{k}: {v}" for k, v in provider.config.known_limits.items())
            limits_label = QLabel(f"LÍMITES CONOCIDOS:\n{limits_text}")
            limits_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: {BG_DEEP}; padding: 6px; border: 1px solid {BORDER_SOFT};")
            limits_label.setWordWrap(True)
            layout.addWidget(limits_label)

        # Botones
        btns = QHBoxLayout()
        btns.addStretch(1)
        test_btn = QPushButton("PROBAR TRAS GUARDAR")
        test_btn.clicked.connect(self._test_connection)
        btns.addWidget(test_btn)
        save_btn = QPushButton("GUARDAR")
        save_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 16px;")
        save_btn.clicked.connect(self._save)
        btns.addWidget(save_btn)
        cancel_btn = QPushButton("CANCELAR")
        cancel_btn.clicked.connect(self.close)
        btns.addWidget(cancel_btn)
        layout.addLayout(btns)

    def _on_enabled_toggled(self, checked: bool):
        self.enabled_check.setText("HABILITADO" if checked else "DESHABILITADO")
        self.enabled_check.setStyleSheet(
            f"QPushButton {{ background: {GREEN if checked else RED_DARK}; "
            f"border: 1px solid {GREEN if checked else RED}; color: {WHITE}; padding: 4px 8px; }}"
        )

    def _test_connection(self):
        # En implementación real, esto sería async
        QMessageBox.information(self, "Probar Conexión", "Guarde y use CONECTAR / CATÁLOGO en modo MANUAL. Guardian solicitará autorización antes de I/O.")

    def _save(self):
        url = self.url_edit.text().strip()
        allowed = {
            "nvidia": ("https://integrate.api.nvidia.com/v1",),
            "ollama": ("http://localhost:11434", "http://127.0.0.1:11434"),
            "openai": ("", "https://api.openai.com", "https://api.openai.com/v1"),
            "anthropic": ("", "https://api.anthropic.com"),
            "opencode": ("",),
        }
        if self.provider.provider_type in allowed and url.rstrip("/") not in allowed[self.provider.provider_type]:
            QMessageBox.warning(self, "Destino", "Destino no admitido. Use el endpoint oficial; nunca incluya credenciales en la URL.")
            return
        key = self.api_key_edit.text().strip()
        if key:
            from mosi_security.vault import store_api_key, VaultError
            try:
                store_api_key(self.provider.provider_type, key)
            except VaultError as error:
                QMessageBox.warning(self, "Vault", str(error))
                return
            finally:
                self.api_key_edit.clear()
        old_url = self.provider.config.base_url
        self.provider.config.name = self.name_edit.text().strip() or self.provider.config.name
        self.provider.config.model = self.model_combo.currentData() or self.model_combo.currentText().strip()
        self.provider.config.base_url = url
        self.provider.config.enabled = self.enabled_check.isChecked()
        if old_url != self.provider.config.base_url or not self.provider.config.enabled:
            self.provider.set_status(ProviderStatus.DISCONNECTED)
        self.accept()


class AIConnectionCenter(QWidget):
    """Panel principal AI Connection Center."""

    modality_changed = pyqtSignal(str)
    models_changed = pyqtSignal()
    discovery_requested = pyqtSignal(str)
    active_changed = pyqtSignal()
    revoke_requested = pyqtSignal()
    archive_changed = pyqtSignal(bool)
    history_requested = pyqtSignal()
    evidence_requested = pyqtSignal(str, str)
    wizard_requested = pyqtSignal()
    diagnose_requested = pyqtSignal()

    def __init__(self, parent=None, router=None):
        super().__init__(parent)
        self.router = router if router is not None else AIRouter(ProviderRegistry())
        config_error = ""
        try:
            for entry in json.loads(db.get_setting("provider_configs", "[]")):
                keys = ("id", "name", "provider_type", "enabled", "base_url", "model")
                config = ProviderConfig.from_value({k: entry[k] for k in keys if k in entry})
                if self.router.get_provider(config.id) is None:
                    self.router.add_provider(config)
        except (ValueError, TypeError) as error:
            config_error = f"Configuración de proveedor inválida: {error}"
        self.setMinimumWidth(0)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Header con selector de modalidad
        header = QHBoxLayout()
        header.addWidget(label("AI CONNECTION CENTER", RED, 9, bold=True))
        header.addStretch(1)

        layout.addLayout(header)
        modality_row = QHBoxLayout()
        modality_row.addWidget(label("MODALIDAD:", MUTED, 8))
        self.modality_combo = QComboBox()
        self.modality_combo.setFont(font(7))
        for mod in Modality:
            self.modality_combo.addItem(mod.value.replace("_", " ").title(), mod.value)
            if mod in (Modality.AUTO, Modality.COUNCIL):
                self.modality_combo.model().item(self.modality_combo.count() - 1).setEnabled(False)
                self.modality_combo.setItemData(self.modality_combo.count() - 1,
                                               "BLOQUEADO: reglas de selección, costos y consultas múltiples no validadas",
                                               Qt.ItemDataRole.ToolTipRole)
        self.modality_combo.setCurrentText(self.router.get_modality().value.replace("_", " ").title())
        self.modality_combo.currentIndexChanged.connect(self._on_modality_changed)
        self.modality_combo.selection_rejected.connect(lambda reason: self.status_label.setText(reason))
        self.modality_combo.setMinimumWidth(180)
        modality_row.addWidget(self.modality_combo)
        modality_row.addStretch(1)

        layout.addLayout(modality_row)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        layout.addWidget(self.tabs, 1)

        self.tabs.addTab(self._providers_tab(), "PROVEEDORES")
        self.tabs.addTab(self._models_tab(), "MODELOS")
        self.tabs.addTab(self._status_tab(), "ESTADO")

        # Status bar
        self.status_label = label("NVIDIA: validación externa pendiente · OpenCode: bloqueo de aislamiento · OpenAI/Anthropic: PENDIENTE", MUTED, 7)
        self.status_label.setWordWrap(True)
        if config_error:
            self.status_label.setText(config_error)
        layout.addWidget(self.status_label)

        # Timer para actualizar estado
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(lambda: self._refresh_status() if self.isVisible() else None)
        self.update_timer.start(5000)
        self._refresh_status()

    def _providers_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        # Lista de proveedores
        self.providers_list = QListWidget()
        self.providers_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}")
        self.providers_list.itemClicked.connect(self._on_provider_clicked)
        self.providers_list.itemDoubleClicked.connect(lambda item: self._configure_provider(item.provider))
        self.providers_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.providers_list.customContextMenuRequested.connect(self._show_provider_menu)
        layout.addWidget(self.providers_list, 1)

        # Botones
        btns = QHBoxLayout()
        add_btn = QPushButton("AÑADIR PROVEEDOR")
        add_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 12px;")
        add_btn.clicked.connect(self._add_provider)
        btns.addWidget(add_btn)
        test_all_btn = QPushButton("CONECTAR / CATÁLOGO")
        test_all_btn.clicked.connect(self._test_all_connections)
        btns.addWidget(test_all_btn)
        btns.addStretch(1)
        layout.addLayout(btns)
        extra = QHBoxLayout()
        for text, handler in (("ASISTENTE DE CONEXIÓN", self.wizard_requested.emit),
                               ("DIAGNÓSTICO", self.diagnose_requested.emit),
                               ("CONFIGURAR", self._configure_selected),
                               ("CREDENCIALES / VAULT", self._credentials),
                               ("REVOCAR PERMISOS", self.revoke_requested.emit)):
            button = QPushButton(text)
            button.clicked.connect(handler)
            extra.addWidget(button)
        layout.addLayout(extra)

        return page

    def _models_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        self.models_list = QListWidget()
        self.models_list.itemClicked.connect(self._select_model_item)
        self.models_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}")
        layout.addWidget(self.models_list, 1)

        refresh_btn = QPushButton("ACTUALIZAR MODELOS")
        refresh_btn.clicked.connect(self._refresh_models)
        layout.addWidget(refresh_btn)
        evidence = QPushButton("REGISTRAR EVIDENCIA FREE DE MODELO SELECCIONADO")
        evidence.clicked.connect(self._record_free)
        layout.addWidget(evidence)

        return page

    def _status_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.status_text = QLabel()
        self.status_text.setStyleSheet(f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; background: {BG_DEEP}; padding: 10px; border: 1px solid {BORDER_SOFT};")
        self.status_text.setWordWrap(True)
        self.status_text.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.status_text, 1)
        self.archive_check = QCheckBox("Guardar conversaciones (SQLite local SIN CIFRAR; no incluya credenciales)")
        self.archive_check.toggled.connect(self.archive_changed.emit)
        layout.addWidget(self.archive_check)
        history = QPushButton("VER / ELIMINAR HISTORIAL LOCAL")
        history.clicked.connect(self.history_requested.emit)
        layout.addWidget(history)

        return page

    def _refresh_status(self):
        # Actualizar lista de proveedores
        selected = self.providers_list.currentItem()
        selected_id = selected.provider.config.id if selected else None
        self.providers_list.clear()
        for provider in self.router.registry.get_all_providers():
            item = ProviderListItem(provider)
            self.providers_list.addItem(item)
            if provider.config.id == selected_id:
                self.providers_list.setCurrentItem(item)

        # Actualizar modelos
        self.models_list.clear()
        models = self.router.get_available_models()
        if models:
            for m in models:
                item = QListWidgetItem(f"{m['name']}  ·  {m.get('provider_name', m.get('provider', '?'))} · {m.get('cost_status', 'local')}")
                if m.get("free_evidence"):
                    item.setToolTip(json.dumps(m["free_evidence"], ensure_ascii=False))
                item.setData(Qt.ItemDataRole.UserRole, (m["provider_id"], m["id"]))
                self.models_list.addItem(item)
        else:
            self.models_list.addItem(QListWidgetItem("No hay modelos disponibles (conecte proveedores)"))

        # Actualizar status tab
        summary = self.router.get_status_summary()
        status_lines = [
            f"MODALIDAD ACTUAL: {self.router.get_modality().value}",
            f"PROVEEDOR ACTIVO: {self.router.get_active_provider().display_name if self.router.get_active_provider() else 'Ninguno'}",
            "",
            f"Total: {summary['total']}  Conectados: {summary['connected']}  Errores: {summary['error']}",
            "",
            "POR TIPO:"
        ]
        for t, count in summary['by_type'].items():
            status_lines.append(f"  {t}: {count}")
        self.status_text.setText("\n".join(status_lines))

    def _on_modality_changed(self):
        mod_value = self.modality_combo.currentData()
        if mod_value:
            self.modality_changed.emit(mod_value)
            self._refresh_status()

    def _on_provider_clicked(self, item: ProviderListItem):
        # Mostrar detalles en status tab
        self.tabs.setCurrentIndex(2)
        provider = item.provider
        detail = [
            f"PROVEEDOR: {provider.display_name} ({provider.provider_type})",
            f"ESTADO: {provider.status.value}",
            f"MODELO: {provider.config.model or '—'}",
            f"BASE URL: {provider.config.base_url or '—'}",
            f"HABILITADO: {'Sí' if provider.config.enabled else 'No'}",
            f"GRATUITO: {'DEMO local' if provider.provider_type == 'demo' else 'NO CONFIRMADO para el modelo/cuenta'}",
            f"LOCAL: {'Sí' if provider.config.is_local else 'No'}",
            f"REQUIERE AUTH: {'Sí' if provider.config.requires_auth else 'No'}",
            "",
            "LÍMITES CONOCIDOS:",
        ]
        for k, v in provider.config.known_limits.items():
            detail.append(f"  {k}: {v}")
        self.status_text.setText("\n".join(detail))

    def _show_provider_menu(self, pos):
        item = self.providers_list.itemAt(pos)
        if not item:
            return
        provider = item.provider
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }} QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}")
        config_action = menu.addAction("Configurar")
        connect_action = menu.addAction("Conectar" if provider.status != ProviderStatus.CONNECTED else "Desconectar")
        test_action = menu.addAction("Probar conexión")
        set_active = menu.addAction("Establecer como activo")
        remove_action = menu.addAction("Eliminar")
        action = menu.exec(self.providers_list.mapToGlobal(pos))
        if action == config_action:
            self._configure_provider(provider)
        elif action == connect_action:
            self._toggle_connection(provider)
        elif action == test_action:
            self._test_provider(provider)
        elif action == set_active:
            self.router.set_active_provider(provider.config.id)
            self.active_changed.emit()
            self._refresh_status()
        elif action == remove_action:
            self._remove_provider(provider)

    def _configure_provider(self, provider):
        dialog = ProviderConfigDialog(provider, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._save_configs()
        self._refresh_status()
        self.models_changed.emit()

    def _save_configs(self):
        # Sólo metadatos explícitos. Nunca api_key, extra_params ni sesiones.
        keys = ("id", "name", "provider_type", "enabled", "base_url", "model")
        data = [{k: getattr(p.config, k) for k in keys}
                for p in self.router.registry.get_all_providers()
                if p.config.id != "demo-default"]
        db.set_setting("provider_configs", json.dumps(data))

    def _toggle_connection(self, provider):
        # En implementación real sería async
        if provider.status == ProviderStatus.CONNECTED:
            provider.set_status(ProviderStatus.DISCONNECTED)
        elif provider.provider_type == "demo":
            provider.set_status(ProviderStatus.CONNECTED)
        else:
            self.discovery_requested.emit(provider.config.id)
            return  # Do not cancel the just-opened authorization via models_changed.
        self._refresh_status()
        self.models_changed.emit()

    def _test_provider(self, provider):
        self.discovery_requested.emit(provider.config.id)

    def _remove_provider(self, provider):
        reply = QMessageBox.question(self, "Confirmar", f"¿Eliminar proveedor {provider.display_name}?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.router.remove_provider(provider.config.id)
            self._save_configs()
            self._refresh_status()
            self.models_changed.emit()

    def _add_provider(self):
        provider_types = [
            ("demo", "DEMO OFFLINE", "Simulación local sin API"),
            ("ollama", "OLLAMA (LOCAL)", "Modelos locales via Ollama"),
            ("opencode", "OPENCODE", "Detección oficial; transporte bloqueado por aislamiento"),
            ("nvidia", "NVIDIA NIM", "Requiere API key NVIDIA"),
            ("openai", "OPENAI", "Requiere API key OpenAI"),
            ("anthropic", "ANTHROPIC CLAUDE", "Requiere API key Anthropic"),
        ]
        items = [f"{name} — {desc}" for _, name, desc in provider_types]
        choice, ok = QInputDialog.getItem(self, "Añadir Proveedor", "Tipo:", items, 0, False)
        if not ok:
            return
        idx = items.index(choice)
        provider_type = provider_types[idx][0]

        # Crear config básica
        config = ProviderConfig(
            id=f"{provider_type}-{len(self.router.registry.get_provider_by_type(provider_type)) + 1}",
            name=provider_types[idx][1],
            provider_type=provider_type,
            enabled=True
        )
        if provider_type == "ollama":
            config.base_url = "http://localhost:11434"
        elif provider_type == "nvidia":
            config.base_url = "https://integrate.api.nvidia.com/v1"
        elif provider_type in ("openai", "anthropic"):
            config.base_url = "https://api." + ("nvidia.com" if provider_type == "nvidia" else "openai.com" if provider_type == "openai" else "anthropic.com")

        provider = self.router.add_provider(config)
        if provider.provider_type == "demo":
            provider.set_status(ProviderStatus.CONNECTED)
        self._save_configs()
        self._refresh_status()

    def _test_all_connections(self):
        item = self.providers_list.currentItem()
        if item:
            self._test_provider(item.provider)
        else:
            self.status_label.setText("Seleccione un proveedor; cada catálogo requiere autorización Guardian (MANUAL).")

    def _refresh_models(self):
        self._test_all_connections()

    def _configure_selected(self):
        item = self.providers_list.currentItem()
        if item:
            self._configure_provider(item.provider)

    def _credentials(self):
        from ui3.widgets.secure_vault_panel import SecureVaultPanel
        dialog = QDialog(self)
        dialog.setWindowTitle("BYOK · NVIDIA / OpenAI / Anthropic")
        layout = QVBoxLayout(dialog)
        layout.addWidget(SecureVaultPanel(dialog))
        dialog.resize(600, 550)
        dialog.exec()

    def _select_model_item(self, item):
        value = item.data(Qt.ItemDataRole.UserRole)
        if value:
            provider_id, model = value
            p = self.router.get_provider(provider_id)
            p.config.model = model
            self.router.set_active_provider(provider_id)
            self._save_configs()
            self.active_changed.emit()

    def _record_free(self):
        item = self.models_list.currentItem()
        value = item.data(Qt.ItemDataRole.UserRole) if item else None
        if value:
            self.evidence_requested.emit(value[0], value[1])
        else:
            self.status_label.setText("Seleccione un modelo de catálogo recibido; no se acepta una etiqueta Free genérica.")


# Función de compatibilidad para uso desde run_demo_v2
def create_ai_connection_center(parent=None) -> AIConnectionCenter:
    return AIConnectionCenter(parent)
