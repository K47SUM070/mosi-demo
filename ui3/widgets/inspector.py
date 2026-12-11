"""Panel derecho Inspector Contextual MOSI 3.2 — información relevante para la tarea actual."""

from __future__ import annotations

import socket
from datetime import timedelta

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy,
    QScrollArea, QToolButton, QVBoxLayout, QWidget,
)

from demo_data.catalog import SPECIALISTS, model_rows
from ui3.widgets.selectors import ReliableComboBox as QComboBox
from ui3.theme import (
    AMBER, BG_DEEP, BORDER_SOFT, CYAN, DIM, GREEN, MUTED, PANEL_ALT,
    RED, RED_BRIGHT, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import Badge, MetricRow, QuickTile, Sparkline, TechPanel, label

try:
    import psutil
except ImportError:
    psutil = None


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


class PCInfoPanel(TechPanel):
    """Panel gráfico de información completa del equipo (PC INFO)."""

    def __init__(self, parent=None):
        super().__init__("PC INFO", RED, parent, cut=6)
        self.set_badge("LECTURA DIRECTA")
        self.setMinimumHeight(0)

        # Cache de datos estáticos
        self._static_cache: dict = {}
        self._cache_valid = False

        # Scroll area para contenido
        self.scroll = QScrollArea(self.body)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(4, 4, 4, 4)
        self.content_layout.setSpacing(8)

        self.scroll.setWidget(self.content)
        self.body_layout.addWidget(self.scroll, 1)

        # Crear secciones gráficas
        self._create_sections()
        self.refresh()

    def _create_sections(self) -> None:
        """Crea las secciones gráficas del panel."""
        self.sections = {}

        # 1. SISTEMA
        self.sections["system"] = self._create_section_widget(
            "SISTEMA", "cpu",
            ["hostname", "os", "kernel", "arch", "uptime"]
        )

        # 2. PROCESADOR
        self.sections["cpu"] = self._create_section_widget(
            "PROCESADOR", "chip",
            ["model", "cores_physical", "cores_logical", "freq_current", "freq_max"]
        )

        # 3. MEMORIA
        self.sections["memory"] = self._create_section_widget(
            "MEMORIA", "memory",
            ["total", "used", "available", "percent", "swap_total", "swap_used", "swap_percent", "zram"]
        )

        # 4. GPU
        self.sections["gpu"] = self._create_section_widget(
            "GPU", "monitor",
            ["model", "vram", "type"]
        )

        # 5. ALMACENAMIENTO
        self.sections["storage"] = self._create_section_widget(
            "ALMACENAMIENTO", "disk",
            ["partitions"]
        )

        # 6. TEMPERATURAS
        self.sections["thermal"] = self._create_section_widget(
            "TEMPERATURAS", "thermometer",
            ["sensors"]
        )

        # 7. BATERÍA
        self.sections["battery"] = self._create_section_widget(
            "BATERÍA", "battery",
            ["status"]
        )

        # 8. RED
        self.sections["network"] = self._create_section_widget(
            "RED", "wifi",
            ["interfaces"]
        )

        # 8. TIEMPO DE ACTIVIDAD
        self.sections["uptime"] = self._create_section_widget(
            "TIEMPO DE ACTIVIDAD", "clock",
            ["uptime"]
        )

    def _create_section_widget(self, title: str, icon: str, fields: list[str]) -> QWidget:
        """Crea un widget de sección con título, icono y campos."""
        section = QWidget()
        section.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        layout = QVBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # Header con icono y título
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 2)
        # Icono simple (texto)
        icon_label = QLabel(self._get_icon_char(icon))
        icon_label.setStyleSheet(f"color: {RED}; font-family: 'DejaVu Sans Mono'; font-size: 10pt;")
        icon_label.setFixedWidth(18)
        header.addWidget(icon_label)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {RED_BRIGHT}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; font-weight: bold;")
        header.addWidget(title_label)
        header.addStretch(1)

        # Badge de estado
        badge = QLabel("LECTURA DIRECTA")
        badge.setStyleSheet(f"color: {GREEN}; font-family: 'DejaVu Sans Mono'; font-size: 6pt; background: transparent;")
        header.addWidget(badge)

        layout.addLayout(header)

        # Línea separadora
        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {RED_DARK};")
        layout.addWidget(line)

        # Contenedor de campos
        fields_container = QWidget()
        fields_container.setProperty("dynamic_fields", "partitions" in fields or "interfaces" in fields)
        fields_layout = QVBoxLayout(fields_container)
        fields_layout.setContentsMargins(8, 2, 2, 2)
        fields_layout.setSpacing(2)

        # Crear labels para cada campo
        field_labels = {}
        for field in fields:
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)

            label_widget = QLabel(self._format_field_name(field))
            label_widget.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
            label_widget.setFixedWidth(110)
            label_widget.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            value_widget = QLabel("—")
            value_widget.setStyleSheet(f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
            value_widget.setWordWrap(True)
            value_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            value_widget.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

            row.addWidget(label_widget)
            row.addWidget(value_widget, 1)
            fields_layout.addLayout(row)
            field_labels[field] = value_widget

        # Para particiones e interfaces, usamos layout especial
        if "partitions" in fields or "interfaces" in fields:
            fields_container.setLayout(fields_layout)
            layout.addWidget(fields_container)
        else:
            fields_container.setLayout(fields_layout)
            layout.addWidget(fields_container)

        section.setProperty("field_labels", field_labels)
        return section

    def _get_icon_char(self, icon: str) -> str:
        icons = {
            "cpu": "⬡", "memory": "▣", "chip": "◆", "monitor": "□",
            "disk": "◇", "thermometer": "▲", "battery": "▇",
            "wifi": "♢", "clock": "◆", "system": "⬡"
        }
        return icons.get(icon, "◆")

    def _format_field_name(self, field: str) -> str:
        names = {
            "hostname": "Hostname",
            "os": "Sistema Op.",
            "kernel": "Kernel",
            "arch": "Arquitectura",
            "uptime": "Actividad",
            "model": "Modelo",
            "cores_physical": "Núcleos fís.",
            "cores_logical": "Hilos lóg.",
            "freq_current": "Freq. actual",
            "freq_max": "Freq. máx.",
            "total": "Total",
            "used": "Usada",
            "available": "Disponible",
            "percent": "Uso %",
            "swap_total": "Swap total",
            "swap_used": "Swap usada",
            "swap_percent": "Swap %",
            "zram": "ZRAM",
            "model": "Modelo",
            "vram": "VRAM",
            "type": "Tipo",
            "partitions": "Particiones",
            "sensors": "Sensores",
            "status": "Estado",
            "interfaces": "Interfaces",
        }
        return names.get(field, field.capitalize())

    def _bytes_to_gib(self, bytes_val: int | None) -> str:
        if bytes_val is None:
            return "N/D"
        return f"{bytes_val / (1024**3):.1f} GiB"

    def _get_static_info(self) -> dict:
        """Obtiene info estática del hardware (cacheada)."""
        if self._cache_valid and self._static_cache:
            return self._static_cache

        from platforms.hardware import hardware_info
        info = hardware_info()

        self._static_cache = info
        self._cache_valid = True
        return info

    def refresh(self) -> None:
        """Actualiza todos los valores dinámicos."""
        static = self._get_static_info()

        if psutil:
            # CPU dinámica
            freq = None
            try:
                freq = psutil.cpu_freq()
            except (OSError, RuntimeError, AttributeError, NotImplementedError, psutil.Error):
                pass

            cpu_data = {
                "model": static.get("cpu_model", "N/D"),
                "cores_physical": str(psutil.cpu_count(logical=False) or "N/D"),
                "cores_logical": str(psutil.cpu_count(logical=True) or "N/D"),
                "freq_current": f"{freq.current:.0f} MHz" if freq and freq.current else "N/D",
                "freq_max": f"{freq.max:.0f} MHz" if freq and freq.max else "N/D",
            }

            # Memoria
            vm = psutil.virtual_memory()
            sm = psutil.swap_memory()
            from platforms.hardware import zram_info
            zram = zram_info()

            mem_data = {
                "total": self._bytes_to_gib(vm.total),
                "used": self._bytes_to_gib(vm.used),
                "available": self._bytes_to_gib(vm.available),
                "percent": f"{vm.percent:.1f}%",
                "swap_total": self._bytes_to_gib(sm.total),
                "swap_used": self._bytes_to_gib(sm.used),
                "swap_percent": f"{sm.percent:.1f}%",
                "zram": zram,
            }

            # Discos - filtrar overlay/squashfs en Kali Live
            disk_data = {"partitions": []}
            for part in psutil.disk_partitions(all=False):
                # Ignorar sistemas de archivos virtuales y superpuestos
                if part.fstype in ("squashfs", "iso9660", "overlay", "devtmpfs", "tmpfs", "proc", "sysfs"):
                    continue
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    disk_data["partitions"].append({
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "fstype": part.fstype,
                        "total": self._bytes_to_gib(usage.total),
                        "used": self._bytes_to_gib(usage.used),
                        "free": self._bytes_to_gib(usage.free),
                        "percent": f"{usage.percent:.1f}%",
                    })
                except (OSError, RuntimeError, PermissionError):
                    pass

            # Temperaturas
            thermal_parts = []
            try:
                readings = psutil.sensors_temperatures()
                for key, entries in readings.items():
                    for entry in entries:
                        if entry.current is not None:
                            label = entry.label or key
                            thermal_parts.append(f"{label}: {entry.current:.1f}°C")
            except (AttributeError, OSError, RuntimeError, NotImplementedError, psutil.Error):
                pass
            thermal_data = {"sensors": "  |  ".join(thermal_parts) if thermal_parts else "N/D"}

            # Batería
            bat_data = {"status": "N/D"}
            try:
                battery = psutil.sensors_battery()
                if battery:
                    status = "Cargando" if battery.power_plugged else "Descargando"
                    bat_data["status"] = f"{battery.percent:.1f}% · {status}"
            except (AttributeError, OSError, RuntimeError, NotImplementedError, psutil.Error):
                pass

            # Red
            net_data = {"interfaces": []}
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            for iface, addr_list in addrs.items():
                if iface.startswith(("lo", "docker", "veth", "br-")):
                    continue
                iface_info = {"name": iface, "addresses": [], "up": False, "speed": "N/D"}
                if iface in stats:
                    iface_info["up"] = stats[iface].isup
                    if stats[iface].speed > 0:
                        iface_info["speed"] = f"{stats[iface].speed} Mbps"
                for addr in addr_list:
                    if addr.family == socket.AF_INET:
                        iface_info["addresses"].append(f"IPv4: {addr.address}/{addr.netmask}")
                    elif addr.family == socket.AF_INET6 and not addr.address.startswith("fe80"):
                        iface_info["addresses"].append(f"IPv6: {addr.address}")
                    elif addr.family == getattr(socket, 'AF_PACKET', 0):
                        iface_info["addresses"].append(f"MAC: {addr.address}")
                if iface_info["addresses"] or iface_info["up"]:
                    net_data["interfaces"].append(iface_info)

            # Uptime
            uptime_str = "N/D"
            try:
                boot = psutil.boot_time()
                import time
                uptime_sec = time.time() - boot
                uptime_str = str(timedelta(seconds=int(uptime_sec)))
            except (OSError, RuntimeError):
                pass

        else:
            cpu_data = {k: "N/D" for k in ["model", "cores_physical", "cores_logical", "freq_current", "freq_max"]}
            mem_data = {k: "N/D" for k in ["total", "used", "available", "percent", "swap_total", "swap_used", "swap_percent", "zram"]}
            disk_data = {"partitions": []}
            thermal_data = {"sensors": "N/D"}
            bat_data = {"status": "N/D"}
            net_data = {"interfaces": []}
            uptime_str = "N/D"

        # --- Actualizar UI ---
        # Sistema
        sys_fields = self.sections["system"].property("field_labels")
        if sys_fields:
            sys_fields["hostname"].setText(static.get("hostname", "N/D"))
            sys_fields["os"].setText(static.get("os", "N/D"))
            sys_fields["kernel"].setText(static.get("kernel", "N/D"))
            sys_fields["arch"].setText(static.get("arch", "N/D"))
            sys_fields["uptime"].setText(uptime_str)

        # CPU
        cpu_fields = self.sections["cpu"].property("field_labels")
        if cpu_fields:
            for k, v in cpu_data.items():
                if k in cpu_fields:
                    cpu_fields[k].setText(v)

        # Memoria
        mem_fields = self.sections["memory"].property("field_labels")
        if mem_fields:
            for k, v in mem_data.items():
                if k in mem_fields:
                    mem_fields[k].setText(v)

        # GPU
        gpu_fields = self.sections["gpu"].property("field_labels")
        if gpu_fields:
            gpu_fields["model"].setText(static.get("gpu_model", "N/D"))
            gpu_fields["vram"].setText(static.get("gpu_vram", "N/D"))
            gpu_fields["type"].setText(static.get("gpu_type", "N/D"))

        # Almacenamiento - particiones
        storage_section = self.sections["storage"]
        storage_fields = storage_section.property("field_labels")
        if storage_fields:
            # Limpiar particiones anteriores (mantener solo el header)
            layout = storage_section.layout()
            if layout:
                # Reconstruir lista de particiones
                pass

        # Reconstruir sección de almacenamiento dinámicamente
        self._update_storage_section(disk_data)

        # Temperaturas
        therm_fields = self.sections["thermal"].property("field_labels")
        if therm_fields:
            therm_fields["sensors"].setText(thermal_data.get("sensors", "N/D"))

        # Batería
        bat_fields = self.sections["battery"].property("field_labels")
        if bat_fields:
            bat_fields["status"].setText(bat_data.get("status", "N/D"))

        # Red
        self._update_network_section(net_data)

        # Uptime
        uptime_fields = self.sections["uptime"].property("field_labels")
        if uptime_fields:
            uptime_fields["uptime"].setText(uptime_str)

    def _update_storage_section(self, disk_data: dict) -> None:
        """Actualiza la sección de almacenamiento con barras gráficas."""
        section = self.sections["storage"]
        # Encontrar el contenedor de campos
        for i in range(section.layout().count()):
            item = section.layout().itemAt(i)
            if item and item.widget() and item.widget().property("dynamic_fields"):
                container = item.widget()
                layout = container.layout()
                # Limpiar filas de particiones (desde la 2da en adelante)
                while layout.count():
                    child = layout.takeAt(layout.count() - 1)
                    if child.widget():
                        child.widget().deleteLater()
                    elif child.layout():
                        self._clear_layout(child.layout())

                # Añadir particiones
                for part in disk_data.get("partitions", []):
                    self._add_partition_row(layout, part)

                if not disk_data.get("partitions"):
                    row = QHBoxLayout()
                    label_widget = QLabel("N/D · sin particiones disponibles")
                    label_widget.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
                    row.addWidget(label_widget)
                    layout.addLayout(row)
                break

    def _add_partition_row(self, parent_layout: QVBoxLayout, part: dict) -> None:
        """Añade una fila de partición con barra de uso."""
        # Fila principal
        main_row = QHBoxLayout()
        main_row.setContentsMargins(0, 2, 0, 2)
        main_row.setSpacing(6)

        # Dispositivo y punto de montaje
        dev_label = QLabel(f"{part['device']} ({part['fstype']}) → {part['mountpoint']}")
        dev_label.setStyleSheet(f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; font-size: 6.5pt;")
        dev_label.setWordWrap(True)
        dev_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        main_row.addWidget(dev_label, 2)

        # Porcentaje
        pct_label = QLabel(part['percent'])
        pct_label.setStyleSheet(f"color: {RED_BRIGHT}; font-family: 'DejaVu Sans Mono'; font-size: 7pt; font-weight: bold;")
        pct_label.setFixedWidth(45)
        pct_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        main_row.addWidget(pct_label)

        parent_layout.addLayout(main_row)

        # Barra gráfica
        bar_row = QHBoxLayout()
        bar_row.setContentsMargins(8, 0, 0, 4)
        bar_row.setSpacing(4)

        try:
            used_gib = float(part['used'].replace(" GiB", ""))
            total_gib = float(part['total'].replace(" GiB", ""))
            free_gib = float(part['free'].replace(" GiB", ""))
            pct = used_gib / total_gib if total_gib > 0 else 0
        except (ValueError, AttributeError):
            pct = 0

        bar = QProgressBar()
        bar.setFixedHeight(6)
        bar.setRange(0, 1000)
        bar.setValue(round(min(1.0, max(0.0, pct)) * 1000))
        bar.setTextVisible(False)
        bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        color = RED if pct > .9 else AMBER if pct > .75 else GREEN
        bar.setStyleSheet(f"""
            QProgressBar {{ background: {BG_DEEP}; border: 1px solid {BORDER_SOFT}; }}
            QProgressBar::chunk {{ background: {color}; }}
        """)

        bar_row.addWidget(bar, 3)
        bar_row.addWidget(QLabel(f"{part['used']} / {part['total']}"), 1)
        parent_layout.addLayout(bar_row)

    def _update_network_section(self, net_data: dict) -> None:
        """Actualiza la sección de red con interfaces."""
        section = self.sections["network"]
        for i in range(section.layout().count()):
            item = section.layout().itemAt(i)
            if item and item.widget() and item.widget().property("dynamic_fields"):
                container = item.widget()
                layout = container.layout()
                # Limpiar filas de interfaces
                while layout.count():
                    child = layout.takeAt(layout.count() - 1)
                    if child.widget():
                        child.widget().deleteLater()
                    elif child.layout():
                        self._clear_layout(child.layout())

                for iface in net_data.get("interfaces", []):
                    # Fila principal
                    main_row = QHBoxLayout()
                    main_row.setContentsMargins(0, 2, 0, 2)
                    main_row.setSpacing(6)

                    status_color = GREEN if iface["up"] else RED
                    name_label = QLabel(f"{iface['name']} · {'UP' if iface['up'] else 'DOWN'} · {iface['speed']}")
                    name_label.setStyleSheet(f"color: {status_color}; font-family: 'DejaVu Sans Mono'; font-size: 6.5pt; font-weight: bold;")
                    main_row.addWidget(name_label, 1)

                    layout.addLayout(main_row)

                    # Direcciones
                    for addr in iface.get("addresses", []):
                        addr_row = QHBoxLayout()
                        addr_row.setContentsMargins(8, 0, 0, 1)
                        addr_label = QLabel(addr)
                        addr_label.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 6pt;")
                        addr_row.addWidget(addr_label)
                        layout.addLayout(addr_row)

                if not net_data.get("interfaces"):
                    row = QHBoxLayout()
                    label_widget = QLabel("N/D · sin interfaces disponibles")
                    label_widget.setStyleSheet(f"color: {MUTED}; font-family: 'DejaVu Sans Mono'; font-size: 7pt;")
                    row.addWidget(label_widget)
                    layout.addLayout(row)
                break

    def _clear_layout(self, layout) -> None:
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
            elif child.layout():
                self._clear_layout(child.layout())


class InspectorPanel(QWidget):
    """Inspector contextual derecho — colapsable, redimensionable."""

    collapse_requested = pyqtSignal()
    width_changed = pyqtSignal(int)
    navigate = pyqtSignal(str)
    model_changed = pyqtSignal(str)
    specialist_changed = pyqtSignal(str)
    pc_info_requested = pyqtSignal(bool)  # True = mostrar PC INFO, False = volver al inspector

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
        self._pc_info_mode = False
        self.setMinimumWidth(self.MIN_WIDTH)
        self.setMaximumWidth(self.MAX_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
        self.setMinimumHeight(0)
        self.setMouseTracking(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 4, 4)
        layout.setSpacing(5)

        # Barra superior con botones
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
        self.pc_info_btn = QPushButton("PC INFO")
        self.pc_info_btn.setToolTip("Ver información completa del equipo")
        self.pc_info_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; "
            f"color: {CYAN}; font-family: 'DejaVu Sans Mono'; "
            f"font-size: 7pt; padding: 1px 4px; }}"
            f"QPushButton:hover {{ color: {RED}; }}"
        )
        self.pc_info_btn.clicked.connect(self._toggle_pc_info)
        bar.addWidget(self.pc_info_btn)
        self.back_to_inspector_btn = QPushButton("VOLVER AL INSPECTOR")
        self.back_to_inspector_btn.setToolTip("Restaurar paneles del inspector")
        self.back_to_inspector_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; "
            f"color: {AMBER}; font-family: 'DejaVu Sans Mono'; "
            f"font-size: 7pt; padding: 1px 4px; }}"
            f"QPushButton:hover {{ color: {RED}; }}"
        )
        self.back_to_inspector_btn.clicked.connect(lambda: self._toggle_pc_info(False))
        self.back_to_inspector_btn.setVisible(False)
        bar.addWidget(self.back_to_inspector_btn)
        layout.addLayout(bar)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setMinimumSize(0, 0)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        self.panels_layout = QVBoxLayout(content)
        self.panels_layout.setContentsMargins(0, 0, 0, 0)
        self.panels_layout.setSpacing(4)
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
            self.panels_layout.addWidget(toggle)
            self.panels_layout.addWidget(panel)
            return toggle

        # Guardar referencias a los toggles y paneles para restaurar
        self._section_toggles = {}
        self._section_panels = {}

        # Telemetría compacta
        self.telemetry = TelemetryCompact(self)
        self._section_toggles["Telemetría"] = add_section(self.telemetry, "Telemetría")
        self._section_panels["Telemetría"] = self.telemetry

        # Modelo activo
        self.model_panel = SelectorPanel("MODELO ACTIVO", "NO CONECTADO", self)
        self.model_panel.add_items([("demo", "OFFLINE", "Motor local, no IA generativa")])
        self.model_panel.changed.connect(self.model_changed.emit)
        self._section_toggles["Modelo"] = add_section(self.model_panel, "Modelo")
        self._section_panels["Modelo"] = self.model_panel

        # Especialista
        self.specialist_panel = SelectorPanel("ESPECIALISTA", "PERFIL", self)
        self.specialist_panel.add_items([
            (key, text, detail) for key, text, detail in SPECIALISTS
        ])
        self.specialist_panel.changed.connect(self.specialist_changed.emit)
        self._section_toggles["Especialista"] = add_section(self.specialist_panel, "Especialista")
        self._section_panels["Especialista"] = self.specialist_panel

        # Misión activa
        self.mission_panel = MissionPanel(self)
        self._section_toggles["Misión"] = add_section(self.mission_panel, "Misión")
        self._section_panels["Misión"] = self.mission_panel

        # Herramientas
        self.tools_panel = ToolsPanel(self)
        self._section_toggles["Herramientas"] = add_section(self.tools_panel, "Herramientas")
        self._section_panels["Herramientas"] = self.tools_panel
        for key, tile in self.tools_panel.tools.items():
            tile.clicked.connect(lambda checked=False, k=key: self.navigate.emit(
                {"system": "hardware", "hash": "herramientas", "logs": "logs", "export": "export"}[k]))

        # Autorizaciones
        self.auth_panel = AuthPanel(self)
        self._section_toggles["Guardian"] = add_section(self.auth_panel, "Guardian")
        self._section_panels["Guardian"] = self.auth_panel

        # PC INFO Panel (inicialmente oculto)
        self.pc_info_panel = PCInfoPanel(self)
        self.pc_info_panel.setVisible(False)
        self.panels_layout.addWidget(self.pc_info_panel)

        self.panels_layout.addStretch(1)

        self.setStyleSheet("QWidget { background: transparent; }")

    def _toggle_pc_info(self, show: bool | None = None):
        """Alterna entre vista PC INFO y inspector normal."""
        if show is None:
            show = not self._pc_info_mode
        self._pc_info_mode = show

        if show:
            # Ocultar paneles normales y sus toggles
            for panel in self._section_panels.values():
                panel.setVisible(False)
            for toggle in self._section_toggles.values():
                toggle.setVisible(False)
            # Mostrar PC INFO
            self.pc_info_panel.setVisible(True)
            self.pc_info_panel.refresh()
            self.pc_info_btn.setVisible(False)
            self.back_to_inspector_btn.setVisible(True)
            self.pc_info_requested.emit(True)
        else:
            # Restaurar paneles normales
            for panel in self._section_panels.values():
                panel.setVisible(True)
            for toggle in self._section_toggles.values():
                toggle.setVisible(True)
            # Ocultar PC INFO
            self.pc_info_panel.setVisible(False)
            self.pc_info_btn.setVisible(True)
            self.back_to_inspector_btn.setVisible(False)
            self.pc_info_requested.emit(False)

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
