"""Panel Misiones y Encomiendas MOSI 3.2 — CRUD completo con estados y avances."""

from __future__ import annotations

import json
from datetime import datetime
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QInputDialog, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
    QSplitter, QVBoxLayout, QWidget,
)

from mosi_data.database import db
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font, qcolor,
)
from ui3.widgets.common import label


STATUS_COLORS = {
    "PENDIENTE": MUTED,
    "PLANIFICADA": CYAN,
    "EN CURSO": AMBER,
    "REVISIÓN": WHITE,
    "BLOQUEADA": RED,
    "COMPLETADA": GREEN,
    "ARCHIVADA": DIM,
}

PRIORITY_ORDER = {"CRÍTICA": 0, "ALTA": 1, "NORMAL": 2, "BAJA": 3}


class MissionEditor(QWidget):
    """Editor de misión completa."""

    saved = pyqtSignal(int)
    deleted = pyqtSignal(int)
    cancelled = pyqtSignal()

    def __init__(self, mission_id: int | None = None, parent=None):
        super().__init__(parent)
        self.mission_id = mission_id
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.addWidget(label("EDITOR DE MISIÓN", RED, 9, bold=True))
        toolbar.addStretch(1)
        self.save_btn = QPushButton("GUARDAR")
        self.save_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 12px;")
        self.save_btn.clicked.connect(self._save)
        toolbar.addWidget(self.save_btn)
        self.delete_btn = QPushButton("ELIMINAR")
        self.delete_btn.setStyleSheet(f"color: {RED};")
        self.delete_btn.clicked.connect(self._delete)
        toolbar.addWidget(self.delete_btn)
        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.clicked.connect(self.cancelled.emit)
        toolbar.addWidget(self.cancel_btn)
        layout.addLayout(toolbar)

        # Formulario
        form = QFormLayout()
        form.setSpacing(6)

        self.mission_id_edit = QLineEdit()
        self.mission_id_edit.setPlaceholderText("Ej: M-001, E-001")
        form.addRow(label("ID Misión:", MUTED, 8), self.mission_id_edit)

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Título de la misión")
        form.addRow(label("Título:", MUTED, 8), self.title_edit)

        self.objective_edit = QPlainTextEdit()
        self.objective_edit.setPlaceholderText("Objetivo principal...")
        self.objective_edit.setMaximumHeight(60)
        form.addRow(label("Objetivo:", MUTED, 8), self.objective_edit)

        self.scope_edit = QPlainTextEdit()
        self.scope_edit.setPlaceholderText("Alcance y límites...")
        self.scope_edit.setMaximumHeight(60)
        form.addRow(label("Alcance:", MUTED, 8), self.scope_edit)

        self.constraints_edit = QPlainTextEdit()
        self.constraints_edit.setPlaceholderText("Una restricción por línea")
        self.constraints_edit.setMaximumHeight(60)
        form.addRow(label("Restricciones:", MUTED, 8), self.constraints_edit)

        self.acceptance_edit = QPlainTextEdit()
        self.acceptance_edit.setPlaceholderText("Un criterio por línea")
        self.acceptance_edit.setMaximumHeight(60)
        form.addRow(label("Criterios aceptación:", MUTED, 8), self.acceptance_edit)

        # Fila prioridad/estado
        pe_row = QHBoxLayout()
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["CRÍTICA", "ALTA", "NORMAL", "BAJA"])
        pe_row.addWidget(label("Prioridad:", MUTED, 8))
        pe_row.addWidget(self.priority_combo)
        self.status_combo = QComboBox()
        self.status_combo.addItems(["PENDIENTE", "PLANIFICADA", "EN CURSO", "REVISIÓN", "BLOQUEADA", "COMPLETADA", "ARCHIVADA"])
        pe_row.addWidget(label("Estado:", MUTED, 8))
        pe_row.addWidget(self.status_combo)
        form.addRow(pe_row)

        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("tag1, tag2, tag3")
        form.addRow(label("Tags:", MUTED, 8), self.tags_edit)

        layout.addLayout(form)

        # Progreso
        prog_row = QHBoxLayout()
        prog_row.addWidget(label("Progreso:", MUTED, 8))
        self.done_edit = QLineEdit()
        self.done_edit.setPlaceholderText("0")
        self.done_edit.setFixedWidth(50)
        prog_row.addWidget(self.done_edit)
        prog_row.addWidget(label("/", MUTED, 8))
        self.total_edit = QLineEdit()
        self.total_edit.setPlaceholderText("0")
        self.total_edit.setFixedWidth(50)
        prog_row.addWidget(self.total_edit)
        prog_row.addStretch(1)
        layout.addLayout(prog_row)

        if mission_id:
            self._load(mission_id)

    def _load(self, mission_id: int):
        m = db.get_mission(mission_id)
        if not m:
            return
        self.mission_id_edit.setText(m["mission_id"])
        self.title_edit.setText(m["title"])
        self.objective_edit.setPlainText(m["objective"] or "")
        self.scope_edit.setPlainText(m["scope"] or "")
        self.constraints_edit.setPlainText("\n".join(json.loads(m["constraints"])))
        self.acceptance_edit.setPlainText("\n".join(json.loads(m["acceptance_criteria"])))
        self.priority_combo.setCurrentText(m["priority"])
        self.status_combo.setCurrentText(m["status"])
        self.tags_edit.setText(", ".join(json.loads(m["tags"])))
        self.done_edit.setText(str(m["progress_done"]))
        self.total_edit.setText(str(m["progress_total"]))

    def _save(self):
        mission_id_str = self.mission_id_edit.text().strip()
        title = self.title_edit.text().strip()
        if not mission_id_str or not title:
            QMessageBox.warning(self, "Validación", "ID de misión y Título son obligatorios.")
            return

        objective = self.objective_edit.toPlainText().strip()
        scope = self.scope_edit.toPlainText().strip()
        constraints = [l.strip() for l in self.constraints_edit.toPlainText().splitlines() if l.strip()]
        acceptance = [l.strip() for l in self.acceptance_edit.toPlainText().splitlines() if l.strip()]
        priority = self.priority_combo.currentText()
        status = self.status_combo.currentText()
        tags = [t.strip() for t in self.tags_edit.text().split(",") if t.strip()]

        try:
            done = int(self.done_edit.text() or 0)
            total = int(self.total_edit.text() or 0)
        except ValueError:
            done = total = 0

        if self.mission_id:
            db.update_mission(self.mission_id,
                title=title, objective=objective, scope=scope,
                constraints=constraints, acceptance_criteria=acceptance,
                priority=priority, status=status, tags=tags,
                progress_done=done, progress_total=total
            )
            # Actualizar mission_id si cambió
            if mission_id_str != db.get_mission(self.mission_id)["mission_id"]:
                db.update_mission(self.mission_id, mission_id=mission_id_str)
            self.saved.emit(self.mission_id)
        else:
            # Verificar unicidad
            existing = db.get_mission_by_id(mission_id_str)
            if existing:
                QMessageBox.warning(self, "Error", f"Ya existe una misión con ID '{mission_id_str}'")
                return
            mid = db.create_mission(mission_id_str, title, objective, scope, constraints, acceptance, priority, tags)
            db.update_mission(mid, status=status, progress_done=done, progress_total=total)
            self.mission_id = mid
            self.saved.emit(mid)

    def _delete(self):
        if self.mission_id:
            reply = QMessageBox.question(
                self, "Confirmar", "¿Eliminar esta misión permanentemente?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_mission(self.mission_id, confirm=True)
                self.deleted.emit(self.mission_id)


class MissionTaskEditor(QWidget):
    """Editor de tarea de misión."""

    saved = pyqtSignal()
    cancelled = pyqtSignal()

    def __init__(self, mission_id: int, task_id: int | None = None, parent=None):
        super().__init__(parent)
        self.mission_id = mission_id
        self.task_id = task_id

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        toolbar = QHBoxLayout()
        toolbar.addWidget(label("TAREA DE MISIÓN", RED, 9, bold=True))
        toolbar.addStretch(1)
        self.save_btn = QPushButton("GUARDAR")
        self.save_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 4px 12px;")
        self.save_btn.clicked.connect(self._save)
        toolbar.addWidget(self.save_btn)
        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.clicked.connect(self.cancelled.emit)
        toolbar.addWidget(self.cancel_btn)
        layout.addLayout(toolbar)

        form = QFormLayout()
        self.title_edit = QLineEdit()
        form.addRow(label("Título:", MUTED, 8), self.title_edit)
        self.desc_edit = QPlainTextEdit()
        self.desc_edit.setMaximumHeight(60)
        form.addRow(label("Descripción:", MUTED, 8), self.desc_edit)
        self.status_combo = QComboBox()
        self.status_combo.addItems(["PENDIENTE", "EN CURSO", "REVISIÓN", "COMPLETADA", "BLOQUEADA"])
        form.addRow(label("Estado:", MUTED, 8), self.status_combo)
        layout.addLayout(form)

    def _save(self):
        title = self.title_edit.text().strip()
        if not title:
            QMessageBox.warning(self, "Validación", "El título es obligatorio.")
            return
        desc = self.desc_edit.toPlainText().strip()
        status = self.status_combo.currentText()
        if self.task_id:
            db.update_mission_task(self.task_id, title=title, description=desc, status=status)
        else:
            db.add_mission_task(self.mission_id, title, desc)
            db.update_mission_task(db.fetchone("SELECT last_insert_rowid() as id")["id"], status=status)
        self.saved.emit()


class MissionListItem(QListWidgetItem):
    def __init__(self, mission: dict):
        super().__init__()
        self.mission_data = mission
        status = mission["status"]
        color = STATUS_COLORS.get(status, WHITE)
        done = mission["progress_done"]
        total = mission["progress_total"]
        prog = f" ({done}/{total})" if total > 0 else ""
        self.setText(f"[{mission['mission_id']}] {mission['title']}{prog}  ·  {status}")
        self.setForeground(qcolor(color))


class MissionsPanel(QWidget):
    """Panel principal de Misiones."""

    mission_selected = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(600)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.addWidget(label("MISIONES Y ENCOMIENDAS", RED, 9, bold=True))
        toolbar.addStretch(1)

        self.status_filter = QComboBox()
        self.status_filter.setFont(font(7))
        self.status_filter.addItem("Todos los estados", "")
        self.status_filter.addItems(["PENDIENTE", "PLANIFICADA", "EN CURSO", "REVISIÓN", "BLOQUEADA", "COMPLETADA", "ARCHIVADA"])
        self.status_filter.currentIndexChanged.connect(self._filter)
        toolbar.addWidget(self.status_filter)

        self.new_btn = QPushButton("NUEVA MISIÓN")
        self.new_btn.setStyleSheet(f"background: {RED_DARK}; border: 1px solid {RED}; color: {WHITE}; padding: 3px 10px;")
        self.new_btn.clicked.connect(self._new_mission)
        toolbar.addWidget(self.new_btn)

        self.export_btn = QPushButton("EXPORTAR INVENTARIO")
        self.export_btn.clicked.connect(self._export_inventory)
        toolbar.addWidget(self.export_btn)

        layout.addLayout(toolbar)

        # Splitter principal: lista | detalle
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)

        # Lista
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}")
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.splitter.addWidget(self.list_widget)

        # Detalle (editor + tareas + logs)
        self.detail_widget = QWidget()
        detail_layout = QVBoxLayout(self.detail_widget)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(4)

        self.editor = None
        self.splitter.addWidget(self.detail_widget)
        self.splitter.setSizes([300, 0])

        # Status
        self.status_label = label("0 misiones", MUTED, 7)
        layout.addWidget(self.status_label)

        self._load_missions()

    def _load_missions(self, status: str | None = None):
        self.list_widget.clear()
        missions = db.list_missions(status=status) if status else db.list_missions()
        for m in missions:
            self.list_widget.addItem(MissionListItem(m))
        self.status_label.setText(f"{len(missions)} misiones")

    def _on_item_clicked(self, item: MissionListItem):
        self._show_detail(item.mission_data["id"])

    def _show_detail(self, mission_id: int):
        self.mission_selected.emit(db.get_mission(mission_id))
        # Limpiar detail widget
        for i in reversed(range(self.detail_widget.layout().count())):
            w = self.detail_widget.layout().itemAt(i).widget()
            if w:
                w.deleteLater()

        # Editor de misión
        self.editor = MissionEditor(mission_id)
        self.editor.saved.connect(lambda mid: self._refresh_after_save(mid))
        self.editor.deleted.connect(self._on_mission_deleted)
        self.editor.cancelled.connect(self._hide_detail)
        self.detail_widget.layout().addWidget(self.editor)

        # Tareas
        from PyQt6.QtWidgets import QLabel
        tasks_label = QLabel("TAREAS")
        tasks_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-weight: bold; font-size: 9pt; padding-top: 8px;")
        self.detail_widget.layout().addWidget(tasks_label)

        self.tasks_list = QListWidget()
        self.tasks_list.setMaximumHeight(150)
        self.tasks_list.setStyleSheet(f"QListWidget {{ background: {BG_DEEP}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}")
        self.tasks_list.itemDoubleClicked.connect(self._edit_task)
        self.detail_widget.layout().addWidget(self.tasks_list)

        tasks_toolbar = QHBoxLayout()
        add_task = QPushButton("AÑADIR TAREA")
        add_task.setStyleSheet(f"background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; padding: 2px 8px; font-size: 7pt;")
        add_task.clicked.connect(lambda: self._add_task(mission_id))
        tasks_toolbar.addWidget(add_task)
        tasks_toolbar.addStretch(1)
        self.detail_widget.layout().addLayout(tasks_toolbar)

        # Logs
        logs_label = QLabel("REGISTRO DE AVANCES")
        logs_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-weight: bold; font-size: 9pt; padding-top: 8px;")
        self.detail_widget.layout().addWidget(logs_label)

        self.logs_list = QListWidget()
        self.logs_list.setMaximumHeight(120)
        self.logs_list.setStyleSheet(f"QListWidget {{ background: {BG_DEEP}; border: 1px solid {BORDER_SOFT}; color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; }}")
        self.detail_widget.layout().addWidget(self.logs_list)

        logs_toolbar = QHBoxLayout()
        add_log = QPushButton("AÑADIR ENTRADA")
        add_log.setStyleSheet(f"background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; padding: 2px 8px; font-size: 7pt;")
        add_log.clicked.connect(lambda: self._add_log(mission_id))
        logs_toolbar.addWidget(add_log)
        logs_toolbar.addStretch(1)
        self.detail_widget.layout().addLayout(logs_toolbar)

        self._load_tasks(mission_id)
        self._load_logs(mission_id)

        self.splitter.setSizes([300, 500])

    def _refresh_after_save(self, mission_id: int):
        self._load_missions(status=self.status_filter.currentData() or None)
        self._show_detail(mission_id)

    def _on_mission_deleted(self, mission_id: int):
        self._load_missions(status=self.status_filter.currentData() or None)
        self._hide_detail()

    def _hide_detail(self):
        self.splitter.setSizes([self.width(), 0])
        if self.editor:
            self.editor.deleteLater()
            self.editor = None

    def _new_mission(self):
        self._show_detail_new()

    def _show_detail_new(self):
        for i in reversed(range(self.detail_widget.layout().count())):
            w = self.detail_widget.layout().itemAt(i).widget()
            if w:
                w.deleteLater()
        self.editor = MissionEditor()
        self.editor.saved.connect(lambda mid: self._refresh_after_save(mid))
        self.editor.cancelled.connect(self._hide_detail)
        self.detail_widget.layout().addWidget(self.editor)
        self.splitter.setSizes([300, 500])

    def _add_task(self, mission_id: int):
        task_editor = MissionTaskEditor(mission_id)
        task_editor.saved.connect(lambda: self._load_tasks(mission_id))
        task_editor.cancelled.connect(task_editor.deleteLater)
        # Mostrar en dialog
        from PyQt6.QtWidgets import QDialog, QVBoxLayout
        dialog = QDialog(self)
        dialog.setWindowTitle("Nueva Tarea")
        dialog.setMinimumWidth(400)
        layout = QVBoxLayout(dialog)
        layout.addWidget(task_editor)
        dialog.exec()

    def _edit_task(self, item):
        # Implementar edición de tarea existente
        pass

    def _load_tasks(self, mission_id: int):
        self.tasks_list.clear()
        tasks = db.get_mission_tasks(mission_id)
        for t in tasks:
            status_icon = "✅" if t['status'] == "COMPLETADA" else "⬜"
            item = QListWidgetItem(f"{status_icon} {t['title']}  ·  {t['status']}")
            item.setData(Qt.ItemDataRole.UserRole, t['id'])
            self.tasks_list.addItem(item)

    def _load_logs(self, mission_id: int):
        self.logs_list.clear()
        logs = db.get_mission_logs(mission_id)
        for log in logs:
            self.logs_list.addItem(QListWidgetItem(f"[{log['created_at']}] [{log['log_type']}] {log['message']}"))

    def _add_log(self, mission_id: int):
        message, ok = QInputDialog.getMultiLineText(self, "Nueva entrada", "Mensaje:")
        if not ok or not message.strip():
            return
        log_type, ok = QInputDialog.getItem(self, "Tipo", "Tipo de entrada:", ["INFO", "PROGRESS", "BLOCKER", "DECISION", "NOTE"], 0, False)
        if not ok:
            return
        db.add_mission_log(mission_id, message.strip(), log_type)
        self._load_logs(mission_id)

    def _filter(self):
        status = self.status_filter.currentData()
        self._load_missions(status=status if status else None)

    def _show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }} QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}")
        edit_action = menu.addAction("Editar")
        export_action = menu.addAction("Exportar (MD)")
        delete_action = menu.addAction("Eliminar")
        action = menu.exec(self.list_widget.mapToGlobal(pos))
        if action == edit_action:
            self._on_item_clicked(item)
        elif action == export_action:
            self._export_mission(item.mission_data["id"])
        elif action == delete_action:
            reply = QMessageBox.question(self, "Confirmar", "¿Eliminar esta misión?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_mission(item.mission_data["id"], confirm=True)
                self._load_missions(status=self.status_filter.currentData() or None)

    def _export_mission(self, mission_id: int):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar misión", f"mision_{mission_id}.md", "Markdown (*.md);;JSON (*.json)")
        if path:
            try:
                fmt = "markdown" if path.endswith(".md") else "json"
                content = db.export_mission(mission_id, fmt)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Misión exportada a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")

    def _export_inventory(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar inventario", "inventario_misiones.md", "Markdown (*.md);;JSON (*.json)")
        if path:
            try:
                missions = db.list_missions(limit=10000)
                if path.endswith(".json"):
                    import json
                    content = json.dumps(missions, ensure_ascii=False, indent=2)
                else:
                    lines = ["# Inventario de Misiones", f"Exportado: {datetime.now().isoformat()}", ""]
                    for m in missions:
                        lines.append(f"- [{m['mission_id']}] {m['title']} — {m['status']} ({m['progress_done']}/{m['progress_total']})")
                    content = "\n".join(lines)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Inventario exportado a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")
