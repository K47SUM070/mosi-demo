"""Panel derecho Inspector Contextual MOSI 3.2 — información relevante para la tarea actual."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy,
    QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

from demo_data.catalog import SPECIALISTS, model_rows
from ui3.widgets.selectors import ReliableComboBox as QComboBox
from ui3.theme import (
    AMBER, BG_DEEP, BORDER_SOFT, CYAN, DIM, GREEN, MUTED, PANEL_ALT,
    RED, TEXT, WHITE, font,
)
from ui3.widgets.common import Badge, MetricRow, QuickTile, Sparkline, TechPanel, label


class TelemetryCompact(TechPanel):
    """Telemetría compacta para el inspector."""

    def __init__(self, parent=None):
        super().__init__("TELEMETRÍA", RED, parent)
        self.set_badge("LECTURA DIRECTA")
        self.rows = {}
        for key, text in (
            ("cpu", "CPU"), ("ram", "RAM"), ("disk", "DISCO"), ("temp", "TEMP"),
        ):
            row = MetricRow(text, self.body)
            self.rows[key] = row
            self.body_layout.addWidget(row)
        self.spark = Sparkline(self.body)
        self.body_layout.addWidget(self.spark)
        self.source = label("· fuente: psutil · local", DIM, 7)
        self.body_layout.addWidget(self.source)
        self.thermal = label("TÉRMICO —", MUTED, 7, bold=True)
        self.body_layout.addWidget(self.thermal)
        self.body_layout.addStretch(1)
        self._thermal_sig = None

    def update_telemetry(self, snap: dict, cpu_history, temp_history, temp_color: str, thermal_text: str) -> None:
        cpu = float(snap.get("cpu_percent", 0.0) or 0.0)
        ram = float(snap.get("ram_percent", 0.0) or 0.0)
        disk = float(snap.get("disk_percent", 0.0) or 0.0)
        temp = snap.get("temperature")
        self.rows["cpu"].set_value(f"{cpu:.1f}%", cpu,
                                   CYAN if cpu < 60 else AMBER)
        ram_used = snap.get("ram_used_gib")
        self.rows["ram"].set_value(
            f"{ram:.0f}%" + (f" · {ram_used:.1f}G" if ram_used else ""),
            ram, CYAN if ram < 75 else AMBER,
        )
        disk_free = snap.get("disk_free_gib")
        self.rows["disk"].set_value(
            f"{disk:.0f}%" + (f" · {disk_free:.1f}G" if disk_free else ""),
            disk, CYAN if disk < 85 else RED,
        )
        if temp is None:
            self.rows["temp"].set_value("N/D", 0.0, MUTED)
        else:
            self.rows["temp"].set_value(f"{float(temp):.0f} °C",
                                        min(100.0, float(temp)), temp_color)
        for key in ("cpu", "ram", "disk"):
            if snap.get(key + "_percent") is None:
                self.rows[key].set_value("N/D", 0, MUTED)
        self.spark.set_data(cpu_history, temp_history)
        signature = (thermal_text, temp_color)
        if signature != self._thermal_sig:
            self._thermal_sig = signature
            self.thermal.setText(thermal_text)
            self.thermal.setStyleSheet(f"color: {temp_color}; background: transparent;")


class SelectorPanel(TechPanel):
    """Panel selector genérico (modelo, especialista, etc.)."""

    changed = pyqtSignal(str)

    def __init__(self, title: str, badge: str, parent=None):
        super().__init__(title, RED, parent, cut=6)
        self.set_badge(badge)
        self.setMinimumHeight(0)
        self.combo = QComboBox(self.body)
        self.combo.setFont(font(7))
        self.combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.body_layout.addWidget(self.combo)
        self.detail = label("", MUTED, 7)
        self.detail.setWordWrap(True)
        self.body_layout.addWidget(self.detail)
        self.body_layout.addStretch(1)

    def add_items(self, rows: list[tuple[str, str, str]]) -> None:
        for value, text, hint in rows:
            self.combo.addItem(text, value)
            self.combo.setItemData(self.combo.count() - 1, hint, Qt.ItemDataRole.ToolTipRole)
        self.combo.currentIndexChanged.connect(self._on_change)

    def _on_change(self, index: int) -> None:
        value = self.combo.itemData(index)
        if value:
            self.changed.emit(str(value))

    def select(self, value: str) -> None:
        index = self.combo.findData(value)
        if index >= 0:
            self.combo.blockSignals(True)
            self.combo.setCurrentIndex(index)
            self.combo.blockSignals(False)

    def set_detail(self, text: str):
        self.detail.setText(text)


class MissionPanel(TechPanel):
    """Panel de misión activa."""

    def __init__(self, parent=None):
        super().__init__("MISIÓN ACTIVA", RED, parent, cut=6)
        self.set_badge("SIN MISIÓN")
        self.title_label = label("—", WHITE, 9, bold=True)
        self.body_layout.addWidget(self.title_label)
        self.objective = label("", TEXT, 8)
        self.objective.setWordWrap(True)
        self.body_layout.addWidget(self.objective)
        self.status = label("PENDIENTE", MUTED, 7, bold=True)
        self.body_layout.addWidget(self.status)
        self.progress = label("", CYAN, 7)
        self.body_layout.addWidget(self.progress)
        self.body_layout.addStretch(1)

    def set_mission(self, mission: dict | None):
        if mission:
            self.set_badge(str(mission.get("mission_id", mission.get("id", "MISIÓN"))))
            self.title_label.setText(mission.get("title", "Sin título"))
            self.objective.setText(mission.get("objective", "Sin objetivo definido"))
            status = mission.get("status", "PENDIENTE")
            colors = {"PENDIENTE": MUTED, "PLANIFICADA": CYAN, "EN CURSO": AMBER,
                      "REVISIÓN": WHITE, "BLOQUEADA": RED, "COMPLETADA": GREEN}
            self.status.setText(f"ESTADO: {status}")
            self.status.setStyleSheet(f"color: {colors.get(status, MUTED)}; background: transparent;")
            done = mission.get("progress_done", mission.get("done", 0))
            total = mission.get("progress_total", mission.get("total", 0))
            if total > 0:
                self.progress.setText(f"Progreso: {done}/{total} tareas")
            else:
                self.progress.setText("")
        else:
            self.set_badge("SIN MISIÓN")
            self.title_label.setText("—")
            self.objective.setText("No hay misión activa")
            self.status.setText("PENDIENTE")
            self.status.setStyleSheet(f"color: {MUTED}; background: transparent;")
            self.progress.setText("")


class ToolsPanel(TechPanel):
    """Panel de estado de herramientas."""

    def __init__(self, parent=None):
        super().__init__("HERRAMIENTAS", RED, parent, cut=6)
        self.set_badge("DISPONIBLES")
        self.tools = {}
        tool_list = [
            ("system", "Sistema", "cpu"),
            ("hash", "SHA-256", "braces"),
            ("logs", "Análisis logs", "logs"),
            ("export", "Exportar", "doc"),
        ]
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        for index, (key, text, icon) in enumerate(tool_list):
            tile = QuickTile(key, text, icon, self.body)
            grid.addWidget(tile, index // 2, index % 2)
            self.tools[key] = tile
        self.body_layout.addLayout(grid)
        self.body_layout.addStretch(1)


class AuthPanel(TechPanel):
    """Panel de autorizaciones (Guardian público)."""

    def __init__(self, parent=None):
        super().__init__("AUTORIZACIONES", RED, parent, cut=6)
        self.set_badge("PENDIENTES: 0")
        self.pending = label("Sin autorizaciones pendientes", MUTED, 8)
        self.pending.setWordWrap(True)
        self.body_layout.addWidget(self.pending)
        self.body_layout.addStretch(1)

    def set_pending(self, count: int, details: str = ""):
        self.set_badge(f"PENDIENTES: {count}")
        if count > 0:
            self.pending.setText(details)
            self.pending.setStyleSheet(f"color: {AMBER}; background: transparent;")
        else:
            self.pending.setText("Sin autorizaciones pendientes")
            self.pending.setStyleSheet(f"color: {MUTED}; background: transparent;")


class InspectorPanel(QWidget):
    """Inspector contextual derecho — colapsable, redimensionable."""

    collapse_requested = pyqtSignal()
    width_changed = pyqtSignal(int)
    navigate = pyqtSignal(str)
    model_changed = pyqtSignal(str)
    specialist_changed = pyqtSignal(str)

    DEFAULT_WIDTH = 300
    COLLAPSED_WIDTH = 0  # Se oculta completamente
    MIN_WIDTH = 240
    MAX_WIDTH = 480

    def __init__(self, parent=None):
        super().__init__(parent)
        self._collapsed = False
        self._drag_active = False
        self._drag_start_x = 0
        self._drag_start_width = self.DEFAULT_WIDTH
        self.setMinimumWidth(self.MIN_WIDTH)
        self.setMaximumWidth(self.MAX_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.setMinimumHeight(0)
        self.setMouseTracking(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 4, 4)
        layout.setSpacing(5)

        # Barra superior con botón ocultar
        bar = QHBoxLayout()
        bar.setContentsMargins(2, 0, 2, 0)
        bar.addStretch(1)
        self.collapse_btn = QPushButton("OCULTAR ▸")
        self.collapse_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; "
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; "
            f"font-size: 7pt; padding: 1px 4px; }}"
            f"QPushButton:hover {{ color: {RED}; }}"
        )
        self.collapse_btn.clicked.connect(self.collapse_requested.emit)
        bar.addWidget(self.collapse_btn)
        layout.addLayout(bar)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setMinimumSize(0, 0)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        panels = QVBoxLayout(content)
        panels.setContentsMargins(0, 0, 0, 0)
        panels.setSpacing(4)
        self.scroll.setWidget(content)
        layout.addWidget(self.scroll, 1)

        def add_section(panel, title):
            toggle = QToolButton()
            toggle.setText("▾ " + title)
            toggle.setCheckable(True)
            toggle.setChecked(True)
            toggle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            toggle.toggled.connect(panel.setVisible)
            panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
            panel.set_badge("")  # Evitar títulos/indicadores superpuestos.
            panels.addWidget(toggle)
            panels.addWidget(panel)

        # Telemetría compacta
        self.telemetry = TelemetryCompact(self)
        add_section(self.telemetry, "Telemetría")

        # Modelo activo
        self.model_panel = SelectorPanel("MODELO ACTIVO", "NO CONECTADO", self)
        self.model_panel.add_items([("demo", "DEMO OFFLINE", "Simulación local, no IA generativa")])
        self.model_panel.changed.connect(self.model_changed.emit)
        add_section(self.model_panel, "Modelo")

        # Especialista
        self.specialist_panel = SelectorPanel("ESPECIALISTA", "PERFIL", self)
        self.specialist_panel.add_items([
            (key, text, detail) for key, text, detail in SPECIALISTS
        ])
        self.specialist_panel.changed.connect(self.specialist_changed.emit)
        add_section(self.specialist_panel, "Especialista")

        # Misión activa
        self.mission_panel = MissionPanel(self)
        add_section(self.mission_panel, "Misión")

        # Herramientas
        self.tools_panel = ToolsPanel(self)
        add_section(self.tools_panel, "Herramientas")
        for key, tile in self.tools_panel.tools.items():
            tile.clicked.connect(lambda checked=False, k=key: self.navigate.emit(
                {"system": "hardware", "hash": "herramientas", "logs": "logs", "export": "export"}[k]))

        # Autorizaciones
        self.auth_panel = AuthPanel(self)
        add_section(self.auth_panel, "Guardian")

        panels.addStretch(1)

        self.setStyleSheet("QWidget { background: transparent; }")

    def set_collapsed(self, collapsed: bool):
        self._collapsed = collapsed
        self.setVisible(not collapsed)

    def toggle_collapsed(self):
        self.set_collapsed(not self._collapsed)

    def update_telemetry(self, snap, cpu_history, temp_history, temp_color, thermal):
        self.telemetry.update_telemetry(snap, cpu_history, temp_history, temp_color, thermal)

    def set_model(self, name: str):
        self.model_panel.select(name)
        self.model_panel.set_detail("Selección local · motor no conectado")

    def set_specialist(self, name: str):
        self.specialist_panel.select(name)
        self.specialist_panel.set_detail("Perfil local · sin envío automático")

    def set_mission(self, mission: dict | None):
        self.mission_panel.set_mission(mission)

    def set_auth_pending(self, count: int, details: str = ""):
        self.auth_panel.set_pending(count, details)

    # Redimensionamiento con borde izquierdo
    def mouseMoveEvent(self, event):  # noqa: N802
        if self._drag_active:
            delta = self._drag_start_x - event.globalPosition().x()
            new_width = int(max(self.MIN_WIDTH, min(self.MAX_WIDTH, self._drag_start_width + delta)))
            self.setFixedWidth(new_width)
            self.width_changed.emit(new_width)
            event.accept()
            return
        if event.position().x() <= 6:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and event.position().x() <= 6:
            self._drag_active = True
            self._drag_start_x = event.globalPosition().x()
            self._drag_start_width = self.width()
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if self._drag_active:
            self._drag_active = False
            self.unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        if not self._drag_active:
            self.unsetCursor()
        super().leaveEvent(event)
