"""Panel Guardian Public MOSI 3.2 — Visualización y gestión de autorizaciones."""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from mosi_security.guardian import guardian, AuthorizationDecision, AuthorizationScope, ActionRisk
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import TechPanel, label


class GuardianPanel(QWidget):
    """Panel de Guardian Public."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Header
        header = QHBoxLayout()
        header.addWidget(label("GUARDIAN PUBLIC", RED, 9, bold=True))
        header.addStretch(1)
        self.pending_badge = QPushButton("PENDIENTES: 0")
        self.pending_badge.setStyleSheet(f"background: {AMBER}; border: 1px solid {AMBER}; color: {BG}; padding: 2px 8px; font-size: 7pt;")
        header.addWidget(self.pending_badge)
        layout.addLayout(header)

        # Descripción
        desc = QLabel(
            "Sistema de autorización público independiente.\n"
            "Protege al usuario de acciones externas no deseadas.\n"
            "Requiere confirmación antes de enviar datos a proveedores IA."
        )
        desc.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; background: transparent;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Stats
        stats_row = QHBoxLayout()
        self.stats_label = QLabel("Total: 0  Permitidos: 0  Denegados: 0")
        self.stats_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
        stats_row.addWidget(self.stats_label)
        stats_row.addStretch(1)
        clear_session_btn = QPushButton("LIMPIAR SESIÓN")
        clear_session_btn.setStyleSheet(f"background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; padding: 2px 8px; font-size: 7pt;")
        clear_session_btn.clicked.connect(self._clear_session)
        stats_row.addWidget(clear_session_btn)
        layout.addLayout(stats_row)

        # Tabs
        from PyQt6.QtWidgets import QTabWidget
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        layout.addWidget(self.tabs, 1)

        self.tabs.addTab(self._history_tab(), "HISTORIAL")
        self.tabs.addTab(self._policies_tab(), "POLÍTICAS")
        self.tabs.addTab(self._pending_tab(), "PENDIENTES")

        # Botones de exportación
        export_btns = QHBoxLayout()
        export_json = QPushButton("EXPORTAR JSON")
        export_json.clicked.connect(lambda: self._export("json"))
        export_btns.addWidget(export_json)
        export_md = QPushButton("EXPORTAR MARKDOWN")
        export_md.clicked.connect(lambda: self._export("markdown"))
        export_btns.addWidget(export_md)
        export_btns.addStretch(1)
        layout.addLayout(export_btns)

        # Timer para actualizar
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(lambda: self._refresh() if self.isVisible() else None)
        self.update_timer.start(2000)
        self._refresh()

    def _history_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        self.history_list = QListWidget()
        self.history_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}")
        self.history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.history_list.customContextMenuRequested.connect(self._show_history_menu)
        layout.addWidget(self.history_list, 1)
        return page

    def _policies_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        layout.addWidget(label("POLÍTICAS LEGACY · NO CONCEDEN LLAMADAS IA EXTERNAS", CYAN, 8, bold=True))

        self.policies_list = QListWidget()
        self.policies_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}")
        layout.addWidget(self.policies_list, 1)

        policy_btns = QHBoxLayout()
        add_policy = QPushButton("AÑADIR POLÍTICA")
        add_policy.clicked.connect(self._add_policy)
        policy_btns.addWidget(add_policy)
        clear_policies = QPushButton("LIMPIAR TODAS")
        clear_policies.clicked.connect(self._clear_policies)
        policy_btns.addWidget(clear_policies)
        policy_btns.addStretch(1)
        layout.addLayout(policy_btns)

        return page

    def _pending_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(6)

        layout.addWidget(label("SOLICITUDES PENDIENTES DE AUTORIZACIÓN", AMBER, 8, bold=True))

        self.pending_list = QListWidget()
        self.pending_list.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}")
        layout.addWidget(self.pending_list, 1)

        pending_btns = QHBoxLayout()
        resolve_btn = QPushButton("RESOLVER SELECCIONADA")
        resolve_btn.setStyleSheet(f"background: {GREEN}; border: 1px solid {GREEN}; color: {BG}; padding: 4px 10px;")
        resolve_btn.clicked.connect(self._resolve_pending)
        pending_btns.addWidget(resolve_btn)
        deny_btn = QPushButton("DENEGAR")
        deny_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 10px;")
        deny_btn.clicked.connect(lambda: self._resolve_pending(deny=True))
        pending_btns.addWidget(deny_btn)
        pending_btns.addStretch(1)
        layout.addLayout(pending_btns)

        return page

    def _refresh(self):
        # Actualizar badge
        pending = guardian.get_pending_count()
        self.pending_badge.setText(f"PENDIENTES: {pending}")
        self.pending_badge.setStyleSheet(
            f"background: {AMBER if pending > 0 else GREEN}; "
            f"border: 1px solid {AMBER if pending > 0 else GREEN}; "
            f"color: {BG}; padding: 2px 8px; font-size: 7pt;"
        )

        # Actualizar stats
        stats = guardian.get_stats()
        self.stats_label.setText(f"Total: {stats['total_requests']}  Permitidos: {stats['allowed']}  Denegados: {stats['denied']}")

        # Actualizar historial
        self.history_list.clear()
        for record in reversed(guardian.get_history(50)):
            req = record.request
            decision_colors = {
                AuthorizationDecision.ALLOW: GREEN,
                AuthorizationDecision.ALLOW_ONCE: CYAN,
                AuthorizationDecision.ALLOW_SESSION: CYAN,
                AuthorizationDecision.ALLOW_PROVIDER: CYAN,
                AuthorizationDecision.DENY: RED,
            }
            color = decision_colors.get(record.decision, WHITE)
            item = QListWidgetItem(
                f"[{record.timestamp.strftime('%H:%M:%S')}] "
                f"{req.action} @ {req.provider} → {record.decision.value} ({req.risk.value})"
            )
            item.setForeground(qcolor(color))
            item.setData(Qt.ItemDataRole.UserRole, record)
            self.history_list.addItem(item)

        # Actualizar políticas
        self.policies_list.clear()
        for key, decision in guardian.policies.items():
            action, provider = key.split(":", 1) if ":" in key else (key, "")
            decision_enum = AuthorizationDecision(decision)
            colors = {
                AuthorizationDecision.ALLOW: GREEN,
                AuthorizationDecision.ALLOW_ONCE: CYAN,
                AuthorizationDecision.ALLOW_SESSION: CYAN,
                AuthorizationDecision.ALLOW_PROVIDER: CYAN,
                AuthorizationDecision.DENY: RED,
            }
            color = colors.get(decision_enum, WHITE)
            item = QListWidgetItem(f"{action} @ {provider} → {decision}")
            item.setForeground(qcolor(color))
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.policies_list.addItem(item)

        # Actualizar pendientes
        self.pending_list.clear()
        for req_id, req in guardian.pending_requests.items():
            item = QListWidgetItem(
                f"[{req.timestamp.strftime('%H:%M:%S')}] "
                f"{req.action} @ {req.provider} ({req.risk.value})"
            )
            item.setForeground(qcolor(AMBER))
            item.setData(Qt.ItemDataRole.UserRole, req_id)
            item.setToolTip(req.description)
            self.pending_list.addItem(item)
        for req_id, provider, model, action, destination in guardian.external_pending_metadata():
            item = QListWidgetItem(f"{action} @ {provider} · {model or 'catálogo/detección'}")
            item.setForeground(qcolor(AMBER))
            item.setData(Qt.ItemDataRole.UserRole, ("external", req_id))
            item.setToolTip(destination + "\nRevise el payload íntegro en el diálogo Guardian activo.")
            self.pending_list.addItem(item)

    def _show_history_menu(self, pos):
        item = self.history_list.itemAt(pos)
        if not item:
            return
        record = item.data(Qt.ItemDataRole.UserRole)
        if not record:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }} QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}")
        detail_action = menu.addAction("Ver detalle")
        export_action = menu.addAction("Exportar registro")
        action = menu.exec(self.history_list.mapToGlobal(pos))
        if action == detail_action:
            self._show_record_detail(record)
        elif action == export_action:
            self._export_record(record)

    def _show_record_detail(self, record):
        req = record.request
        detail = [
            f"TIMESTAMP: {record.timestamp.isoformat()}",
            f"REQUEST ID: {req.id}",
            f"ACCIÓN: {req.action}",
            f"PROVEEDOR: {req.provider}",
            f"RIESGO: {req.risk.value}",
            f"DESCRIPCIÓN: {req.description}",
            f"DATOS PREVIA: {req.data_preview}",
            f"COSTO ESTIMADO: {req.estimated_cost}",
            f"ALCANCE: {req.scope.value}",
            f"DECISIÓN: {record.decision.value}",
            f"RAZÓN USUARIO: {record.user_reason or '—'}",
            f"METADATOS: {req.metadata}",
        ]
        QMessageBox.information(self, "Detalle de Autorización", "\n".join(detail))

    def _export_record(self, record):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, "Exportar registro", f"auth_{record.request.id}.json", "JSON (*.json)")
        if path:
            import json
            data = {
                "timestamp": record.timestamp.isoformat(),
                "request_id": record.request.id,
                "action": record.request.action,
                "provider": record.request.provider,
                "risk": record.request.risk.value,
                "description": record.request.description,
                "data_preview": record.request.data_preview,
                "estimated_cost": record.request.estimated_cost,
                "scope": record.request.scope.value,
                "decision": record.decision.value,
                "user_reason": record.user_reason,
                "metadata": record.request.metadata,
            }
            with open(path, "w") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "Exportado", f"Registro exportado a:\n{path}")

    def _add_policy(self):
        from PyQt6.QtWidgets import QDialog, QFormLayout, QComboBox, QDialogButtonBox
        dialog = QDialog(self)
        dialog.setWindowTitle("Añadir Política")
        dialog.setMinimumWidth(400)
        layout = QFormLayout(dialog)

        action_combo = QComboBox()
        action_combo.addItems(["ai_completion", "file_read", "file_write", "file_delete", "network_request", "custom"])
        action_combo.setEditable(True)
        layout.addRow("Acción:", action_combo)

        provider_combo = QComboBox()
        provider_combo.addItems(["demo", "openai", "anthropic", "nvidia", "ollama", "opencode", "local", "external"])
        provider_combo.setEditable(True)
        layout.addRow("Proveedor:", provider_combo)

        decision_combo = QComboBox()
        decision_combo.addItems([d.value for d in AuthorizationDecision])
        layout.addRow("Decisión por defecto:", decision_combo)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            action = action_combo.currentText().strip()
            provider = provider_combo.currentText().strip()
            decision = AuthorizationDecision(decision_combo.currentText())
            if action and provider:
                guardian.set_policy(action, provider, decision)
                self._refresh()

    def _clear_policies(self):
        reply = QMessageBox.question(self, "Confirmar", "¿Eliminar todas las políticas?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            guardian.policies.clear()
            guardian._save_policies()
            self._refresh()

    def _clear_session(self):
        guardian.clear_session_allowances()
        QMessageBox.information(self, "Sesión limpiada", "Permisos temporales de sesión eliminados.")
        self._refresh()

    def _resolve_pending(self, deny: bool = False):
        item = self.pending_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Sin selección", "Seleccione una solicitud pendiente.")
            return
        req_id = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(req_id, tuple) and req_id[0] == "external":
            if deny:
                guardian.decide_external(req_id[1], "deny")
                self._refresh()
            else:
                QMessageBox.information(self, "Consentimiento concreto",
                                        "Revise el payload completo y el costo en el diálogo Guardian activo. "
                                        "Este panel no concede permisos amplios.")
            return
        if req_id not in guardian.pending_requests:
            return

        if deny:
            decision = AuthorizationDecision.DENY
            scope = AuthorizationScope.SINGLE_ACTION
        else:
            from PyQt6.QtWidgets import QDialog, QFormLayout, QComboBox, QDialogButtonBox
            dialog = QDialog(self)
            dialog.setWindowTitle("Resolver Solicitud")
            layout = QFormLayout(dialog)

            scope_combo = QComboBox()
            scope_combo.addItems([s.value for s in AuthorizationScope])
            layout.addRow("Alcance:", scope_combo)

            decision_combo = QComboBox()
            decision_combo.addItems([d.value for d in AuthorizationDecision if d != AuthorizationDecision.DENY])
            layout.addRow("Decisión:", decision_combo)

            reason_edit = QLineEdit()
            reason_edit.setPlaceholderText("Razón (opcional)")
            layout.addRow("Razón:", reason_edit)

            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addRow(buttons)

            if dialog.exec() == QDialog.DialogCode.Accepted:
                decision = AuthorizationDecision(decision_combo.currentText())
                scope = AuthorizationScope(scope_combo.currentText())
                user_reason = reason_edit.text().strip()
            else:
                return

        guardian.resolve_pending(req_id, decision, scope, user_reason)
        self._refresh()

    def _export(self, format: str):
        from PyQt6.QtWidgets import QFileDialog
        ext = "json" if format == "json" else "md"
        path, _ = QFileDialog.getSaveFileName(self, f"Exportar log Guardian", f"guardian_log.{ext}", f"{format.upper()} (*.{ext})")
        if path:
            try:
                content = guardian.export_log(format)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Log exportado a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")
