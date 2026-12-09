"""Panel contextual derecho de MOSI 3.1.

COMMAND CENTER muestra telemetría ampliada, selectores y accesos rápidos.
WORKSPACE muestra telemetría compacta y selectores. CLASSIC lo oculta.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QGridLayout, QHBoxLayout, QPushButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from demo_data.catalog import SPECIALISTS, model_rows
from ui3.theme import (
    AMBER, BG_DEEP, BORDER_SOFT, CYAN, DIM, GREEN, MUTED, PANEL_ALT,
    RED, TEXT, WHITE, font,
)
from ui3.widgets.common import (
    Badge, MetricRow, QuickTile, Sparkline, TechPanel, label,
)


class TelemetryPanel(TechPanel):
    def __init__(self, parent=None):
        super().__init__("TELEMETRÍA", RED, parent)
        self.set_badge("LECTURA DIRECTA")
        self.rows = {}
        for key, text in (
            ("cpu", "CPU"), ("ram", "RAM"), ("swap", "SWAP"),
            ("disk", "DISCO"), ("temp", "TEMP"),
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

    def set_compact(self, compact: bool) -> None:
        hidden = [
            (self.rows["swap"], 23),
            (self.spark, 50),
        ]
        for widget, original in hidden:
            widget.setVisible(not compact)
            widget.setMaximumHeight(0 if compact else original)
        layout = self.body_layout
        layout.invalidate()
        layout.activate()

    def update_telemetry(self, snap: dict, cpu_history, temp_history,
                         temp_color: str, thermal_text: str) -> None:
        cpu = float(snap.get("cpu_percent", 0.0) or 0.0)
        ram = float(snap.get("ram_percent", 0.0) or 0.0)
        swap = float(snap.get("swap_percent", 0.0) or 0.0)
        disk = float(snap.get("disk_percent", 0.0) or 0.0)
        temp = snap.get("temperature")
        self.rows["cpu"].set_value(f"{cpu:.1f}%", cpu,
                                   CYAN if cpu < 60 else AMBER)
        ram_used = snap.get("ram_used_gib")
        self.rows["ram"].set_value(
            f"{ram:.0f}%" + (f" · {ram_used:.1f}G" if ram_used else ""),
            ram, CYAN if ram < 75 else AMBER,
        )
        self.rows["swap"].set_value(f"{swap:.0f}%", swap,
                                    CYAN if swap < 25 else AMBER)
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
        for key in ("cpu", "ram", "swap", "disk"):
            if snap.get(key + "_percent") is None:
                self.rows[key].set_value("N/D", 0, MUTED)
        self.spark.set_data(cpu_history, temp_history)
        signature = (thermal_text, temp_color)
        if signature != self._thermal_sig:
            self._thermal_sig = signature
            self.thermal.setText(thermal_text)
            self.thermal.setStyleSheet(
                f"color: {temp_color}; background: transparent;")


class SelectorPanel(TechPanel):
    changed = pyqtSignal(str)

    def __init__(self, title: str, badge: str, parent=None):
        super().__init__(title, RED, parent, cut=6)
        self.set_badge(badge)
        self.setMinimumHeight(88)
        self.combo = QComboBox(self.body)
        self.combo.setFont(font(7))
        self.combo.setSizePolicy(QSizePolicy.Policy.Expanding,
                                 QSizePolicy.Policy.Fixed)
        self.body_layout.addWidget(self.combo)
        self.detail = label("", MUTED, 7)
        self.detail.setWordWrap(True)
        self.body_layout.addWidget(self.detail)
        self.body_layout.addStretch(1)

    def add_items(self, rows: list[tuple[str, str, str]]) -> None:
        for value, text, hint in rows:
            self.combo.addItem(text, value)
            self.combo.setItemData(self.combo.count() - 1, hint,
                                   Qt.ItemDataRole.ToolTipRole)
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


class RightPanel(QWidget):
    navigate = pyqtSignal(str)
    model_changed = pyqtSignal(str)
    specialist_changed = pyqtSignal(str)
    collapse_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(300)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 4, 4)
        layout.setSpacing(5)

        bar = QHBoxLayout()
        bar.setContentsMargins(2, 0, 2, 0)
        bar.addStretch(1)
        self.collapse = QPushButton("OCULTAR ▸", self)
        self.collapse.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none;"
            f" color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            f" font-size: 7pt; padding: 1px 4px; }}"
            f"QPushButton:hover {{ color: {RED}; }}"
        )
        self.collapse.clicked.connect(self.collapse_requested.emit)
        bar.addWidget(self.collapse)
        layout.addLayout(bar)

        self._layout = layout
        self.telemetry = TelemetryPanel(self)
        layout.addWidget(self.telemetry)

        self.model_panel = SelectorPanel("MODELO ACTIVO", "NO CONECTADO", self)
        self.model_panel.add_items([
            (row["name"], row["label"], row["detail"]) for row in model_rows()
        ])
        self.model_panel.changed.connect(self.model_changed.emit)
        layout.addWidget(self.model_panel)

        self.specialist_panel = SelectorPanel("ESPECIALISTA", "PERFIL", self)
        self.specialist_panel.add_items([
            (key, text, detail) for key, text, detail in SPECIALISTS
        ])
        self.specialist_panel.changed.connect(self.specialist_changed.emit)
        layout.addWidget(self.specialist_panel)

        self.quick = TechPanel("ACCESO RÁPIDO", RED, self, cut=6)
        self.quick.set_badge("6")
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        tiles = (
            ("terminal", "TERMINAL", "terminal"),
            ("modelos", "MODELOS", "chip"),
            ("knowledge", "KNOWLEDGE", "book"),
            ("memoria", "MEMORIA", "memory"),
            ("hardware", "HARDWARE", "cpu"),
            ("config", "CONFIG", "settings"),
        )
        for index, (page, text, icon) in enumerate(tiles):
            tile = QuickTile(page, text, icon, self.quick.body)
            tile.clicked_page.connect(self.navigate.emit)
            grid.addWidget(tile, index // 3, index % 3)
        self.quick.body_layout.addLayout(grid)
        layout.addWidget(self.quick)
        layout.addStretch(1)

        self.setStyleSheet("QWidget { background: transparent; }")

    def set_mode(self, mode: str) -> None:
        command = mode == "command"
        self.quick.setVisible(command)
        self.telemetry.set_compact(not command)
        self._layout.setStretchFactor(self.telemetry, 1 if command else 0)
        self.setFixedWidth(300 if command else 272)

    def update_telemetry(self, snap, cpu_history, temp_history, temp_color,
                         thermal):
        self.telemetry.update_telemetry(snap, cpu_history, temp_history,
                                        temp_color, thermal)

    def set_model(self, name: str) -> None:
        self.model_panel.select(name)
        self.model_panel.detail.setText("Selección local · motor no conectado")

    def set_specialist(self, name: str) -> None:
        self.specialist_panel.select(name)
        self.specialist_panel.detail.setText("Perfil local · sin envío automático")
