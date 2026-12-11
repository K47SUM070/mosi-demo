"""Punto de entrada MOSI ASSIST 3.2 PUBLIC EDITION."""

import argparse
import json
import os
import sys
from pathlib import Path
from time import perf_counter

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence, QIcon
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QSplitter, QVBoxLayout, QWidget)

from demo_data.engine import BANNER, Catalog, command
from providers.router import AIRouter, Modality
from providers.registry import ProviderRegistry
from providers.conversation import ConversationController, RequestState, internal_command
from providers.nvidia_provider import ProviderError
from mosi_security.guardian import guardian
from mosi_security.vault import vault
from mosi_data.database import db
from ui3.ai_bridge import ConversationBridge
from ui3.widgets.authorization_dialog import AuthorizationDialog
from demo_data.catalog import PAGES as CATALOG_PAGES
from platforms.metrics import sample, summary
from ui3.loading import LoadingScreen, STAGES, clamp_intro
from ui3.theme import apply_theme, GREEN, AMBER, RED
from ui3.widgets.chat_v2 import ChatHistoryV2, ComposerV2
from ui3.widgets.inspector import InspectorPanel
from ui3.widgets.map import WorldMap
from ui3.widgets.memory_panel import MemoryPanel
from ui3.widgets.missions_panel import MissionsPanel
from ui3.widgets.mini_pau import MiniPau
from ui3.widgets.prompt_library import PromptLibraryDialog
from ui3.widgets.superprompt_studio import SuperpromptStudio
from ui3.widgets.sidebar_v2 import SidebarV2
from ui3.widgets.topbar import TopBar
from ui3.widgets.knowledge_panel import KnowledgePanel
from ui3.widgets.ai_connection_center import AIConnectionCenter
from ui3.widgets.secure_vault_panel import SecureVaultPanel
from ui3.widgets.guardian_panel import GuardianPanel
from ui3.version import SHORT, VERSION
from ui3.widgets.settings_panel import SettingsPanel
from ui3.widgets.tools_panel import LocalToolsPanel
from mosi_control.controller import ControlController
from ui3.widgets.control_console import ControlConsole
from ui3.widgets.command_reference import CommandReference
from ui3.widgets.connection_wizard import ConnectionWizard, ConnectionDiagnose
from mosi_app import APP
from ui3.widgets.profile_manager import ProfileManager


SETTINGS_ORG = APP.settings_org
SETTINGS_APP = APP.settings_app


class Window(QWidget):
    def __init__(self, mode: str, intro_duration: float):
        started = perf_counter()
        super().__init__()
        self.setWindowTitle(SHORT + " · " + APP.label)
        self.resize(1280, 680)
        self.setMinimumSize(900, 500)
        self._ready = False
        self._mode = None
        self.router = AIRouter(ProviderRegistry())
        self.controller = ConversationController(self.router, guardian, db)
        self.ai = ConversationBridge(self.controller, self)
        self.ai.notification.connect(self._ai_event)
        self.ai.authorization_needed.connect(self._authorize_external)
        self._authorization_dialog = None
        self._stream_message = None
        self._request = None
        self._closing = False

        # Configuración persistente
        self.settings = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP)
        self._restore_geometry()

        # Layout principal con splitters
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Top bar
        self.topbar = TopBar()
        self.topbar.mode_changed.connect(self.set_mode)
        self.topbar.model_changed.connect(self._on_model_change)
        self.topbar.connectivity_selector.connectivity_changed.connect(self._on_connectivity_changed)
        main_layout.addWidget(self.topbar)

        # Splitter principal horizontal: sidebar | centro | inspector
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setHandleWidth(4)
        main_layout.addWidget(self.main_splitter, 1)

        # Sidebar izquierdo
        self.sidebar = SidebarV2()
        self.sidebar.navigate.connect(self.navigate)
        self.sidebar.collapsed_changed.connect(self._on_sidebar_collapsed)
        self.sidebar.width_changed.connect(self._save_layout)
        self.main_splitter.addWidget(self.sidebar)

        # Área central con QStackedWidget para cambiar entre chat, memoria, knowledge, misiones
        from PyQt6.QtWidgets import QStackedWidget
        self.center_stack = QStackedWidget()
        self.center_stack.setMinimumSize(0, 0)
        self.center_stack.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.center_column = QWidget()
        center_layout = QVBoxLayout(self.center_column)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)
        center_layout.addWidget(self.center_stack, 1)
        self.main_splitter.addWidget(self.center_column)

        # Página 0: Chat (terminal)
        self.chat_widget = QWidget()
        chat_layout = QVBoxLayout(self.chat_widget)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)
        self.chat = ChatHistoryV2()
        self.chat.new_session_action.triggered.connect(self._reset_conversation)
        self.chat.clear_action.triggered.connect(self._reset_conversation)
        chat_layout.addWidget(self.chat, 1)
        self.composer = ComposerV2()
        self.composer.send_requested.connect(self.send)
        self.composer.prompts_requested.connect(self.library)
        self.composer.library_requested.connect(self.prompt_library)
        self.composer.attach_requested.connect(self._on_attach)
        self.composer.cancel_requested.connect(self._on_cancel)
        self.composer.model_changed.connect(self._on_model_change)
        center_layout.addWidget(self.composer)
        self.center_stack.addWidget(self.chat_widget)
        self._page_widgets = {}

        def add_page(key, widget):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setMinimumSize(0, 0)
            scroll.setWidget(widget)
            self._page_widgets[key] = scroll
            self.center_stack.addWidget(scroll)

        # Página 1: Memoria
        self.memory_panel = MemoryPanel()
        self.memory_panel.note_selected.connect(lambda note: self.chat.append_system(f"Nota seleccionada: {note['title']}", "MEMORIA"))
        add_page("memoria", self.memory_panel)

        # Página 2: Knowledge
        self.knowledge_panel = KnowledgePanel()
        add_page("knowledge", self.knowledge_panel)

        # Página 3: Misiones
        self.missions_panel = MissionsPanel()
        add_page("misiones", self.missions_panel)
        self.missions_panel.mission_selected.connect(self._select_mission)

        # Página 4: AI Connection Center
        self.ai_center = AIConnectionCenter(router=self.router)
        self.ai_center.modality_changed.connect(self._on_modality_changed)
        self.ai_center.discovery_requested.connect(self._discover_provider)
        self.ai_center.models_changed.connect(self._provider_selection_changed)
        self.ai_center.active_changed.connect(self._provider_selection_changed)
        self.ai_center.revoke_requested.connect(self._revoke_permissions)
        self.ai_center.archive_changed.connect(lambda checked: setattr(self.controller, "persist_history", checked))
        self.ai_center.history_requested.connect(self._show_conversation_history)
        self.ai_center.evidence_requested.connect(self._record_free_evidence)
        self.ai_center.wizard_requested.connect(self._open_connection_wizard)
        self.ai_center.diagnose_requested.connect(self._show_connection_diagnose)
        add_page("modelos", self.ai_center)

        # Página 5: Secure Vault
        self.vault_panel = SecureVaultPanel()
        add_page("vault", self.vault_panel)

        # Página 6: Guardian Public
        self.guardian_panel = GuardianPanel()
        add_page("guardian", self.guardian_panel)
        self.config_panel = SettingsPanel(self.settings, self.composer)
        add_page("config", self.config_panel)
        self.tools_panel = LocalToolsPanel()
        add_page("herramientas", self.tools_panel)

        # Inspector derecho
        self.inspector = InspectorPanel()
        self.inspector.collapse_requested.connect(self._toggle_inspector)
        self.inspector.navigate.connect(self.navigate)
        self.inspector.model_changed.connect(self._on_model_change)
        self.inspector.specialist_changed.connect(self._on_specialist_change)
        self.inspector.width_changed.connect(self._save_layout)
        self.main_splitter.addWidget(self.inspector)
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setStretchFactor(2, 0)
        self.main_splitter.splitterMoved.connect(self._save_layout)
        self.topbar.inspector_requested.connect(self._toggle_inspector)
        self.topbar.dashboard_requested.connect(self._toggle_dashboard)
        self.topbar.pc_info_requested.connect(self._toggle_pc_info)

        # Proporciones iniciales: sidebar:centro:inspector = 180:800:300
        self.main_splitter.setSizes([180, 800, 300])

        # Restaurar layout después de que el event loop procese señales iniciales

        # Panel inferior con Mini Pau y Mapa (solo en Command Center)
        self.bottom_widget = QWidget(self.chat_widget)
        self.bottom_widget.setMinimumHeight(110)
        self.bottom_widget.setMaximumHeight(140)
        self.bottom_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        bottom_layout = QHBoxLayout(self.bottom_widget)
        bottom_layout.setContentsMargins(4, 2, 4, 2)
        bottom_layout.setSpacing(4)

        self.pau = MiniPau("full", framed=True)
        self.pau.set_state("idle")
        bottom_layout.addWidget(self.pau, 2)

        self.map = WorldMap()
        bottom_layout.addWidget(self.map, 3)

        # Métricas de texto
        self.metrics_label = QLabel()
        self.metrics_label.setStyleSheet(f"color: #909090; font-family: 'DejaVu Sans Mono'; font-size: 8pt;")
        self.status_bar = QWidget()
        self.status_bar.setFixedHeight(24)
        status_layout = QHBoxLayout(self.status_bar)
        status_layout.setContentsMargins(6, 0, 6, 0)
        status_layout.addWidget(self.metrics_label, 1)
        self.ai_status = QLabel("DEMO OFFLINE · SIN RED")
        self.ai_status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        status_layout.addWidget(self.ai_status, 1)
        main_layout.addWidget(self.status_bar)
        chat_layout.insertWidget(0, self.bottom_widget)

        # Atajos globales
        self._setup_shortcuts()

        # Estado
        self.current_page = "terminal"
        self.cpu_history = []
        self.temp_history = []
        self._processing = False
        self._demo_mode = True
        self._current_model = "demo"
        self._current_specialist = self.settings.value("specialist", "lina")
        self._active_mission = self.settings.value("active_mission", None)
        self.composer.set_text(self.settings.value("draft", ""))
        self.inspector.set_specialist(self._current_specialist)
        if self._active_mission:
            self.inspector.set_mission(db.get_mission(int(self._active_mission)))

        # Aplicar modo inicial
        self.set_mode(mode or self.settings.value("mode", "workspace"))
        self._restore_layout()
        self._ready = True
        self.control = ControlController(self)
        self.console = ControlConsole(self.control, db)
        self.console.presentation.connect(self.show_control)
        self.console_host = QWidget()
        self.console_host.setMinimumHeight(145)
        console_layout = QVBoxLayout(self.console_host)
        console_layout.setContentsMargins(0, 0, 0, 0)
        console_layout.addWidget(self.console)
        center_layout.removeWidget(self.center_stack)
        self.center_splitter = QSplitter(Qt.Orientation.Vertical)
        self.center_splitter.addWidget(self.center_stack)
        self.center_splitter.addWidget(self.console_host)
        self.center_splitter.setSizes([500, 180])
        center_layout.insertWidget(0, self.center_splitter, 1)
        self.console_host.hide()
        self.console_page = QWidget()
        QVBoxLayout(self.console_page).setContentsMargins(0, 0, 0, 0)
        add_page("debug", self.console_page)
        self.reference_panel = CommandReference(self.console)
        add_page("help", self.reference_panel)
        self._console_dialog = None
        self.profile_panel = ProfileManager(self.control, db)
        self.control.profile_manager = self.profile_panel
        add_page("especialistas", self.profile_panel)

        # Timer de telemetría
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)

        self.benchmark = f"Construcción de ventana: {(perf_counter()-started)*1000:.1f} ms."

        # Cargar modelo lista en combinadores
        self._update_model_lists()
        self.refresh()
        QTimer.singleShot(0, self._fit_available)
        self._sync_ai_state()

    def _setup_shortcuts(self):
        self.control_action = QAction(self)
        self.control_action.setShortcut(QKeySequence(self.settings.value("control_shortcut", "F12")))
        self.control_action.triggered.connect(self.toggle_control)
        self.addAction(self.control_action)
        from PyQt6.QtWidgets import QKeySequenceEdit
        shortcut = QKeySequenceEdit(self.control_action.shortcut())
        def update_shortcut(key):
            self.control_action.setShortcut(key)
            self.settings.setValue("control_shortcut", key.toString())
        shortcut.keySequenceChanged.connect(update_shortcut)
        self.config_panel.layout().addRow("MOSI CONTROL CENTER", shortcut)
        # Cambio de modo
        from ui3.widgets.topbar import TopBarModeSelector
        for i, (key, _) in enumerate(TopBarModeSelector.MODES, 1):
            action = QAction(self)
            action.setShortcut(QKeySequence(f"Ctrl+{i}"))
            action.triggered.connect(lambda checked=False, k=key: self.set_mode(k))
            self.addAction(action)

        # F11 pantalla completa
        fs_action = QAction(self)
        fs_action.setShortcut(QKeySequence("F11"))
        fs_action.triggered.connect(self._toggle_fullscreen)
        self.addAction(fs_action)

        # Colapsar sidebar
        sb_action = QAction(self)
        sb_action.setShortcut(QKeySequence("Ctrl+B"))
        sb_action.triggered.connect(self.sidebar.toggle_collapsed)
        self.addAction(sb_action)

        # Colapsar inspector
        ip_action = QAction(self)
        ip_action.setShortcut(QKeySequence("Ctrl+I"))
        ip_action.triggered.connect(self._toggle_inspector)
        self.addAction(ip_action)

    def _restore_geometry(self):
        geom = self.settings.value("geometry")
        if geom:
            self.restoreGeometry(geom)

    def _fit_available(self, area=None):
        area = area if area is not None else self.screen().availableGeometry()
        # Contemplar decoraciones del gestor además de paneles XFCE.
        frame = self.frameGeometry()
        extra_w = max(0, frame.width() - self.width())
        extra_h = max(0, frame.height() - self.height())
        self.resize(min(self.width(), area.width() - extra_w),
                    min(self.height(), area.height() - extra_h))
        frame = self.frameGeometry()
        x = max(area.left(), min(frame.left(), area.right() - frame.width() + 1))
        y = max(area.top(), min(frame.top(), area.bottom() - frame.height() + 1))
        self.move(x, y)
        self.layout().activate()

    def _save_geometry(self):
        self.settings.setValue("geometry", self.saveGeometry())

    def _restore_layout(self):
        saved = self.settings.value(f"layout/{self._mode}")
        if saved:
            self._apply_mode_layout(saved)
            return
        sizes = self.settings.value("splitter_sizes")
        if sizes:
            try:
                self.main_splitter.setSizes([int(s) for s in sizes])
            except (TypeError, ValueError):
                self.settings.remove("splitter_sizes")
        sidebar_collapsed = self.settings.value("sidebar_collapsed", False, type=bool)
        if sidebar_collapsed:
            self.sidebar.set_collapsed(True)
        if hasattr(self, 'inspector'):
            inspector_collapsed = self.settings.value("inspector_collapsed", False, type=bool)
            self.inspector.set_collapsed(inspector_collapsed or self._mode == "classic")

    def _save_layout(self, *args):
        if not self._ready:
            return
        self.settings.setValue("splitter_sizes", self.main_splitter.sizes())
        self.settings.setValue("sidebar_collapsed", self.sidebar._collapsed)
        if hasattr(self, 'inspector'):
            self.settings.setValue("inspector_collapsed", self.inspector._collapsed)
        self.settings.setValue(f"layout/{self._mode}", json.dumps({
            "sizes": self.main_splitter.sizes(),
            "sidebar": self.sidebar._collapsed,
            "inspector": self.inspector._collapsed,
            "dashboard": not self.bottom_widget.isHidden(),
        }))

    def _apply_mode_layout(self, saved):
        try:
            state = json.loads(saved)
            sizes = [int(s) for s in state["sizes"]]
            if len(sizes) != 3 or any(s < 0 for s in sizes):
                raise ValueError("Distribución inválida")
            self.sidebar.set_collapsed(bool(state["sidebar"]))
            self.inspector.set_collapsed(bool(state["inspector"]))
            self.bottom_widget.setVisible(bool(state["dashboard"]))
            self.main_splitter.setSizes(sizes)
        except (TypeError, ValueError, KeyError):
            self.settings.remove(f"layout/{self._mode}")

    def closeEvent(self, event):  # noqa: N802
        self._closing = True
        if not self.ai.shutdown():
            event.ignore()
            QTimer.singleShot(25, self.close)
            return
        guardian.clear_session_allowances()
        vault.lock_vault()
        if self._authorization_dialog:
            self._authorization_dialog.close()
        self.timer.stop()
        self.ai_center.update_timer.stop()
        self.guardian_panel.update_timer.stop()
        self.topbar._timer.stop()
        self._save_geometry()
        self._save_layout()
        self.settings.setValue("mode", self._mode)
        self.settings.setValue("draft", self.composer.edit.toPlainText())
        self.settings.setValue("specialist", self._current_specialist)
        self.settings.setValue("active_mission", self._active_mission)
        self.settings.sync()
        super().closeEvent(event)

    def _toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _on_sidebar_collapsed(self, collapsed: bool):
        if hasattr(self, 'inspector'):
            self._save_layout()

    def _toggle_inspector(self):
        if hasattr(self, 'inspector'):
            self.inspector.toggle_collapsed()
            self._save_layout()

    def _toggle_dashboard(self):
        self.bottom_widget.setVisible(not self.bottom_widget.isVisible())
        self._save_layout()

    def _toggle_pc_info(self, show=None):
        self.inspector.set_collapsed(False)
        self.inspector._toggle_pc_info(show)
        self._save_layout()

    def _select_mission(self, mission):
        self._active_mission = mission["id"]
        self.inspector.set_mission(mission)

    def refresh(self):
        values = sample()
        self.latest_metrics = values
        self.metrics_label.setText(summary(values))
        cpu = values.get("cpu_percent")
        if cpu is not None:
            self.cpu_history = (self.cpu_history + [cpu])[-60:]
            self.sidebar.set_activity(cpu)
        temp = values.get("temperature")
        if temp is not None:
            self.temp_history = (self.temp_history + [temp])[-60:]
        from ui3.theme import RED
        temp_color = RED if temp is not None and temp >= 90 else (AMBER if temp is not None and temp >= 72 else GREEN)
        thermal = f"TÉRMICO: {temp:.0f}°C" if temp else "TÉRMICO: N/D"
        p = self.router.get_active_provider()
        offline = self.router.modality == Modality.DEMO_OFFLINE
        self.sidebar.set_status("DEMO LOCAL" if offline else (p.provider_type.upper() if p else "SIN MOTOR"),
                                "OFFLINE · SIN RED" if offline else self.router.modality.value.upper(),
                                thermal, temp_color)
        self.inspector.update_telemetry(values, self.cpu_history, self.temp_history, temp_color, thermal)
        self.pau.set_conservative(temp is None)
        self.map.set_conservative(temp is None)
        reduced = temp is not None and temp >= 72
        self.pau.set_reduced(reduced)
        self.map.set_reduced(reduced)

    def set_mode(self, mode: str):
        if mode not in ("classic", "workspace", "command"):
            raise ValueError("Modo visual desconocido")
        if self._ready:
            self._save_layout()
        was_ready = self._ready
        self._ready = False
        self._mode = mode
        self.topbar.set_mode(mode)
        # En classic: ocultar inspector y bottom, maximizar chat
        # En workspace: mostrar inspector, ocultar bottom
        # En command: mostrar todo
        classic = mode == "classic"
        workspace = mode == "workspace"
        command = mode == "command"

        self.inspector.set_collapsed(classic)
        self.bottom_widget.setVisible(command)

        if classic:
            # Sidebar colapsado solo iconos
            self.sidebar.set_collapsed(True)
            # Proporciones: sidebar mínimo, centro máximo
            self.main_splitter.setSizes([56, self.width() - 56, 0])
        elif workspace:
            self.sidebar.set_collapsed(False)
            self.inspector.setVisible(True)
            self.main_splitter.setSizes([180, 700, 300])
        elif command:
            self.sidebar.set_collapsed(False)
            self.inspector.setVisible(True)
            self.main_splitter.setSizes([200, 600, 300])
        saved = self.settings.value(f"layout/{mode}")
        if saved:
            self._apply_mode_layout(saved)
        self._ready = was_ready

    def navigate(self, key: str):
        if key == "debug" and hasattr(self, "console"):
            self.show_control("page")
            return
        if key == "export":
            self.chat._export()
            return
        self.current_page = key
        self.sidebar.set_active(key)
        # No emitir inspector.navigate para evitar bucle (el inspector maneja su propia navegación)

        # Cambiar widget central según página
        if key in ("terminal", "inicio"):
            self.center_stack.setCurrentWidget(self.chat_widget)
            self.chat.setVisible(True)
        elif key in self._page_widgets:
            self.center_stack.setCurrentWidget(self._page_widgets[key])
        elif key in ("hardware", "disco"):
            self._toggle_pc_info(True)
            self.center_stack.setCurrentWidget(self.chat_widget)
            self.chat.setVisible(True)
        else:
            # Páginas informativas en el chat
            self.center_stack.setCurrentWidget(self.chat_widget)
            self.chat.setVisible(True)
            details = {
                "hardware": self.metrics_label.text(),
                "disco": self.metrics_label.text(),
                "herramientas": CATALOG_PAGES["guardian"],
                "editor": CATALOG_PAGES["documentos"],
                "especialistas": CATALOG_PAGES["especialistas"],
                "logs": CATALOG_PAGES["logs"],
                "config": CATALOG_PAGES["config"],
            }
            content = "DEMOSTRACIÓN · " + key.upper() + "\n\n" + details.get(key, CATALOG_PAGES.get(key, ""))
            self.chat.append_system(content, key.upper())

    def library(self):
        dialog = SuperpromptStudio(self.composer, self)
        dialog.exec()

    def prompt_library(self):
        PromptLibraryDialog(Catalog(), self.composer, self).exec()

    def _on_attach(self):
        self.navigate("knowledge")
        self.knowledge_panel._import_files()

    def _on_cancel(self):
        self.ai.cancel()
        if self._authorization_dialog:
            self._authorization_dialog.close()

    def _on_model_change(self, model_name: str):
        if hasattr(self, "control"):
            result = self.control.select_model(model_name)
            if result.status == "ERROR":
                self.chat.append_error(result.message)
            return
        if self._processing:
            self._on_cancel()
        if model_name == "demo":
            self.router.set_active_provider("demo-default")
        else:
            row = next((m for m in self.router.get_available_models()
                        if f"{m['provider_id']}::{m['id']}" == model_name), None)
            if row:
                self.router.get_provider(row["provider_id"]).config.model = row["id"]
                self.router.set_active_provider(row["provider_id"])
        self._sync_ai_state()

    def _on_specialist_change(self, specialist: str):
        if hasattr(self, "control") and self.control.profile_manager:
            try:
                self.control.result_ready.emit(self.control.profile_manager.select(specialist))
                return
            except ValueError:
                pass
        self._current_specialist = specialist
        self.inspector.set_specialist(specialist)

    def _on_modality_changed(self, modality: str):
        if hasattr(self, "control"):
            result = self.control.set_modality(modality)
            self.control.result_ready.emit(result)
            return
        self._on_cancel()
        if modality == "demo_offline":
            self.router.set_active_provider("demo-default")
        self._sync_ai_state()
        self.chat.append_system(f"Modalidad: {modality}. AUTO/COUNCIL deshabilitados; FREE ONLY deniega costos desconocidos.", "MODALIDAD")

    def _on_connectivity_changed(self, online: bool):
        """Maneja cambio ONLINE/OFFLINE desde el selector de la barra superior."""
        if online and self.router.modality == Modality.DEMO_OFFLINE:
            self.router.set_modality(Modality.MANUAL)
        elif not online:
            self.router.set_modality(Modality.DEMO_OFFLINE)
        self._sync_ai_state()
        if online:
            self.chat.append_system("Conectividad: ONLINE. Seleccione proveedor y modelo en MODELOS IA.", "CONECTIVIDAD")
        else:
            self.chat.append_system("Conectividad: OFFLINE. Motor demostrativo activo.", "CONECTIVIDAD")

    def _update_model_lists(self):
        models = [{"name": "demo", "label": "OFFLINE · DEMO"}]
        models += [{"name": f"{m['provider_id']}::{m['id']}", "label": f"{m['provider']} · {m['id']}"}
                   for m in self.router.get_available_models() if m["provider"] != "demo"]
        self.composer.set_model_list(models)
        selector = self.topbar.model_selector
        selector.blockSignals(True)
        selector.clear()
        selector.add_models(models)
        selector.blockSignals(False)
        combo = self.inspector.model_panel.combo
        combo.blockSignals(True)
        combo.clear()
        for row in models:
            combo.addItem(row["label"], row["name"])
        combo.blockSignals(False)
        self._sync_ai_state(update_lists=False)

    def _sync_ai_state(self, update_lists=True):
        if not hasattr(self, "inspector"):
            return
        if update_lists:
            self._update_model_lists()
            return
        p = self.router.get_active_provider()
        offline = self.router.modality == Modality.DEMO_OFFLINE
        model = "demo" if offline or not p or p.provider_type == "demo" else f"{p.config.id}::{p.config.model}"
        self._current_model = model
        self._demo_mode = offline
        for combo in (self.topbar.model_selector, self.composer.model_combo, self.inspector.model_panel.combo):
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(model))
            combo.blockSignals(False)
            combo.setToolTip(model)
        modality = self.router.modality.value.replace("_", " ").upper()
        status = "SIN RED" if offline else (p.status.value.upper() if p else "NO DISPONIBLE")
        if not offline and p and p.provider_type == "demo":
            status = "SIN PROVEEDOR EXTERNO"
        color = AMBER if offline else GREEN if p and p.status.value == "connected" else RED if p and p.status.value in ("error", "unauthorized") else AMBER
        # Usar nuevos widgets de conectividad
        online = not offline and p and p.provider_type != "demo"
        self.topbar.connectivity_selector.set_online(online)
        self.topbar.connectivity_chip.set_state(online, p.provider_type.upper() if p else "", p.config.model if online else "")
        self.topbar.set_security("OFFLINE" if offline else "GUARDIAN", guardian=not offline)
        self.composer.set_modality(modality)
        self.composer.set_status("LOCAL" if offline else (p.provider_type.upper() if p else "SIN MOTOR"))
        visible_model = "CATÁLOGO SIMULADO · NO IA GENERATIVA" if model == "demo" else model
        self.inspector.model_panel.set_detail(f"{modality} · {status}\n{visible_model}")
        state = self.ai.state.value
        usage = getattr(self, "_last_usage", None)
        self.ai_status.setText(f"{modality} · {status} · {state} · uso: {usage if usage is not None else 'N/D'}")
        self.ai_status.setToolTip(self.ai_status.text())
        self.inspector.set_auth_pending(1 if self.ai.pending_id else 0, state)

    def send(self, message: str = ""):
        if message and hasattr(self, "control"):
            result = self.control.run(message, "chat")
            if result is not None:
                if not self._closing:
                    self.chat.append_system(result.text(), "CONTROL")
                return
        if self._processing or self._closing:
            return
        if not message:
            return

        # Comandos de control de ventana inmediatos
        key = internal_command(message)
        if key == "exit":
            self.close()
            return
        if key == "clear":
            self._reset_conversation()
            self.chat.clear()
            return
        if key == "new":
            self._reset_conversation()
            self.chat.clear()
            self.chat.append_system("Nueva sesión iniciada.", "NUEVA SESIÓN")
            return
        if key == "export":
            self.chat._export()
            return

        self.navigate("terminal")
        try:
            request = self.controller.prepare(message, self.metrics_label.text(), self.benchmark)
            self.chat.append_exchange("USUARIO", message)
            self._begin_request(request)
        except (ValueError, ProviderError) as error:
            self.chat.append_error(str(error))
            self.composer.set_text(message)  # Rejected prompts remain editable, not lost.

    def _begin_request(self, request):
        self._request = request
        self._stream_message = None
        self._last_usage = None
        self._processing = True
        self.composer.set_processing(True, "PROCESANDO")
        self.ai.submit(request)

    def _provider_selection_changed(self):
        self._on_cancel()
        self._update_model_lists()

    def _show_conversation_history(self):
        from PyQt6.QtWidgets import QDialog, QListWidget, QPlainTextEdit, QPushButton, QVBoxLayout
        dialog = QDialog(self)
        dialog.setWindowTitle("Historial local opcional · SQLite pública sin cifrar")
        layout = QVBoxLayout(dialog)
        sessions = QListWidget()
        for row in db.fetchall("SELECT session_id, MAX(created_at) AS stamp, COUNT(*) AS count FROM conversation_turns GROUP BY session_id ORDER BY stamp DESC"):
            sessions.addItem(f"{row['session_id']} · {row['stamp']} · {row['count']} turnos")
            sessions.item(sessions.count() - 1).setData(Qt.ItemDataRole.UserRole, row["session_id"])
        view = QPlainTextEdit()
        view.setReadOnly(True)
        def show():
            item = sessions.currentItem()
            if item:
                rows = db.load_conversation(item.data(Qt.ItemDataRole.UserRole))
                view.setPlainText("\n\n".join(f"{r['provider']} · {r['model']}\nUSUARIO: {r['prompt']}\nMOSI: {r['response']}\nUso: {r['usage']}" for r in rows))
        sessions.currentRowChanged.connect(show)
        delete = QPushButton("ELIMINAR SESIÓN SELECCIONADA")
        def remove():
            from PyQt6.QtWidgets import QMessageBox
            item = sessions.currentItem()
            if item and QMessageBox.question(dialog, "Eliminar", "¿Eliminar esta conversación guardada?") == QMessageBox.StandardButton.Yes:
                db.delete_conversation(item.data(Qt.ItemDataRole.UserRole))
                sessions.takeItem(sessions.row(item))
                view.clear()
        delete.clicked.connect(remove)
        layout.addWidget(sessions)
        layout.addWidget(view, 1)
        layout.addWidget(delete)
        dialog.resize(650, 500)
        dialog.exec()

    def _discover_provider(self, provider_id):
        if self._processing or self._closing:
            self.ai_center.status_label.setText("Solicitud en curso o cierre pendiente; cancele antes de conectar.")
            return
        try:
            self._begin_request(self.controller.prepare_discovery(provider_id))
        except ValueError as error:
            self.ai_center.status_label.setText(str(error))

    def _authorize_external(self, request_id, operation):
        dialog = AuthorizationDialog(operation, self)
        self._authorization_dialog = dialog
        def resolve():
            guardian.decide_external(request_id, dialog.decision)
            if self._authorization_dialog is dialog:
                self._authorization_dialog = None
            dialog.deleteLater()
        dialog.finished.connect(resolve)
        dialog.show()
        self.guardian_panel._refresh()
        self._sync_ai_state()

    def _revoke_permissions(self):
        self._on_cancel()
        guardian.clear_session_allowances()
        self.chat.append_system("Permisos revocados. Nuevas operaciones requieren autorización.", "GUARDIAN")

    def _record_free_evidence(self, provider_id, model):
        from ui3.widgets.free_evidence import FreeEvidenceDialog
        provider = self.router.get_provider(provider_id)
        if not provider or provider.provider_type != "nvidia":
            self.ai_center.status_label.setText("Registro de evidencia disponible sólo para NVIDIA en esta fase.")
            return
        dialog = FreeEvidenceDialog(self.control.availability, provider, model, self)
        if dialog.exec():
            self.ai_center.status_label.setText("Evidencia local acotada registrada; Guardian sigue obligatorio.")
            self.ai_center._refresh_status()

    def _open_connection_wizard(self):
        from ui3.widgets.connection_wizard import ConnectionWizard
        from mosi_security.guardian import guardian
        from mosi_security.vault import vault
        dialog = ConnectionWizard(self.router, guardian, vault)
        dialog.connection_ready.connect(self._on_wizard_ready)
        dialog.exec()

    def _on_wizard_ready(self, provider_id, config):
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(self, "Listo", f"Proveedor configurado: {config['name']}\n\nAhora seleccione modelo en MODELOS y use CONECTAR / CATÁLOGO.")
        self.ai_center._refresh_status()

    def _show_connection_diagnose(self):
        from ui3.widgets.connection_wizard import ConnectionDiagnose
        dialog = QDialog(self)
        dialog.setWindowTitle("DIAGNÓSTICO DE CONEXIÓN")
        dialog.resize(700, 500)
        layout = QVBoxLayout(dialog)
        diagnose = ConnectionDiagnose(self.router, vault)
        layout.addWidget(diagnose)
        dialog.exec()

    def _reset_conversation(self):
        self._on_cancel()
        self.controller.new_session()

    def _ai_event(self, kind, request_id, value):
        request = self._request
        if not request or request.id != request_id:
            return
        if kind == "delta":
            self._stream_message = self.chat.update_stream(
                self._stream_message, f"MOSI · {request.provider} · {request.model}", value)
        elif kind == "response":
            self._last_usage = value.usage
            emitter = ("MOSI · LOCAL" if value.provider == "local" else
                       "MOSI · DEMOSTRACIÓN" if value.provider == "demo" else
                       f"MOSI · {value.provider} · {value.model}")
            self._stream_message = self.chat.update_stream(self._stream_message, emitter, value.content)
            if value.metadata.get("command"):
                self._command_navigation(value.metadata["command"])
        elif kind == "catalog":
            self.ai_center.status_label.setText("Catálogo recibido. Inferencia: VALIDACIÓN EXTERNA PENDIENTE. Seleccione modelo en MODELOS.")
            self.ai_center._refresh_status()
            self._update_model_lists()
        elif kind == "error":
            self.chat.append_error(value)
            self.ai_center.status_label.setText(value)
            if self._stream_message:
                self.chat.update_stream(self._stream_message, "MOSI · RESPUESTA INCOMPLETA",
                                        self._stream_message["raw_body"] + "\n\n[ERROR: respuesta incompleta]")
        elif kind == "state":
            terminal = value in (RequestState.COMPLETED, RequestState.CANCELLED, RequestState.DENIED, RequestState.ERROR)
            self._processing = not terminal
            self.composer.set_processing(not terminal, value.value)
            if value == RequestState.CANCELLED:
                if self._stream_message:
                    self.chat.update_stream(self._stream_message, "MOSI · CANCELADO",
                                            self._stream_message["raw_body"] + "\n\n[CANCELADO: respuesta incompleta]")
                self.chat.append_system("Procesamiento cancelado por el usuario.", "CANCELADO")
            elif value == RequestState.DENIED:
                self.chat.append_system("Guardian denegó la operación; no se enviaron datos.", "GUARDIAN")
            if terminal:
                dialog, self._authorization_dialog = self._authorization_dialog, None
                if dialog:
                    dialog.blockSignals(True)
                    dialog.close()
                    dialog.deleteLater()
                self._request = None
            self.guardian_panel._refresh()
            if hasattr(self, "control"):
                self.control.notify()
        self._sync_ai_state(update_lists=False)

    def _command_navigation(self, key):
        navigation = {
            "models": "modelos", "connect": "modelos", "disconnect": "modelos",
            "provider": "modelos", "memory": "memoria", "note": "memoria",
            "notes": "memoria", "knowledge": "knowledge", "import": "knowledge",
            "missions": "misiones", "guardian": "guardian", "hardware": "hardware",
            "tools": "herramientas", "settings": "config", "logs": "logs",
            "specialists": "especialistas",
        }
        if key in navigation:
            self.navigate(navigation[key])

    def toggle_geometry(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def toggle_control(self):
        if hasattr(self, "console_host"):
            if self.console_host.isVisible():
                self.console_host.hide()
            else:
                self.show_control("dock")

    def show_control(self, presentation="dock"):
        from PyQt6.QtWidgets import QDialog
        if not hasattr(self, "console"):
            return
        self.console.setParent(None)
        if presentation == "float":
            if self._console_dialog is None:
                self._console_dialog = QDialog(self)
                self._console_dialog.setWindowTitle("MOSI CONTROL CENTER")
                QVBoxLayout(self._console_dialog)
                self._console_dialog.resize(750, 450)
                self._console_dialog.rejected.connect(lambda: self.show_control("dock"))
            self._console_dialog.layout().addWidget(self.console)
            self.console_host.hide()
            self._console_dialog.show()
        elif presentation == "page":
            if self._console_dialog:
                self._console_dialog.hide()
            self.console_page.layout().addWidget(self.console)
            self.console_host.hide()
            self.current_page = "debug"
            self.center_stack.setCurrentWidget(self._page_widgets["debug"])
            self.sidebar.set_active("debug")
        else:
            if self._console_dialog:
                self._console_dialog.hide()
            self.console_host.layout().addWidget(self.console)
            if self.current_page == "debug":
                self.navigate("terminal")
            self.bottom_widget.hide()
            self.console_host.show()
            self.center_splitter.setSizes([max(180, self.height() - 360), 180])
        self.console.show()
        self.console.entry.setFocus()


def main():
    parser = argparse.ArgumentParser(description=BANNER)
    parser.add_argument("--version", action="version", version=SHORT)
    parser.add_argument("--mode", choices=("classic", "workspace", "command"), default=None)
    parser.add_argument("--intro", type=float, default=None, metavar="SECONDS")
    parser.add_argument("--smoke-test", action="store_true", help="Close after rendering the requested mode")
    parser.add_argument("--validation-report", type=Path, help="Write native smoke checks (requires --smoke-test)")
    args = parser.parse_args()
    if args.validation_report and not args.smoke_test:
        parser.error("--validation-report requiere --smoke-test")
    if args.intro is not None and not 0 <= args.intro <= 15:
        parser.error("--intro admite 0 a 15 segundos")
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        os.environ.setdefault("QT_QPA_PLATFORMTHEME", "basic")
    app = QApplication(sys.argv[:1])
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "ui3/assets/k47sum070.png")))
    app.setDesktopFileName("k47sum070-public")
    app.setApplicationName(APP.data_slug)
    app.setApplicationVersion(VERSION)
    settings = QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, SETTINGS_ORG, SETTINGS_APP)
    intro = args.intro if args.intro is not None else clamp_intro(settings.value("intro_duration", 7))
    apply_theme(app)
    started = perf_counter()
    boot = LoadingScreen(intro)
    boot.show()
    app.processEvents()
    boot.set_stage_result(0, True, "Python " + sys.version.split()[0])
    boot.set_stage_result(1, True, QApplication.platformName())
    boot.set_stage_result(2, True, "Tema local aplicado")
    boot.set_stage_result(3, bool(Catalog()), "Catálogo público")
    boot.set_stage_result(4, bool(sample()), "Métricas locales; sensores opcionales")
    assets = Path(__file__).parent / "ui3/assets"
    boot.set_stage_result(5, all((assets / f"mini_pau_{n}.png").is_file() for n in ("master", "portrait")), "Mini Pau P3")
    window = Window(args.mode, intro)
    boot.set_stage_result(6, True, window.benchmark)
    # La apertura no se declara completada antes de mostrar la ventana.
    boot.set_stage(7, "Esperando duración cinematográfica")

    def open_workspace():
        window.show()
        boot.set_stage_result(7, window.isVisible(), "Ventana visible")
        boot.complete()
        if args.smoke_test:
            def finish_smoke():
                try:
                    if args.validation_report:
                        from ui3.bundle_validation import validate
                        args.validation_report.write_text(
                            json.dumps(validate(window), indent=2) + "\n", encoding="utf-8")
                    window.close()
                except Exception as error:
                    if args.validation_report:
                        args.validation_report.write_text(
                            json.dumps({"ok": False, "error_type": type(error).__name__}) + "\n",
                            encoding="utf-8")
                    app.exit(1)
            QTimer.singleShot(300, finish_smoke)

    boot.ready.connect(open_workspace)
    boot.set_telemetry(window.latest_metrics if hasattr(window, 'latest_metrics') else {})
    boot.mark_initialization_done((perf_counter() - started) * 1000)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
