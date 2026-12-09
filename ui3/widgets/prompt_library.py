"""Biblioteca de prompts y editor de superprompt de MOSI 3.1.

Se abre solo cuando el usuario la solicita; no ocupa espacio permanente
debajo del compositor ni escribe los perfiles oficiales.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QTabWidget,
    QVBoxLayout, QWidget,
)

from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, CYAN, DIM, MUTED, PANEL, RED, TEXT, WHITE,
    font,
)

SUPERPROMPT_FIELDS = (
    ("title", "Título"),
    ("objective", "Objetivo"),
    ("context", "Contexto"),
    ("scope", "Alcance"),
    ("restrictions", "Restricciones"),
    ("tools", "Herramientas permitidas"),
    ("files", "Archivos relacionados"),
    ("acceptance", "Criterios de aceptación"),
    ("expected", "Resultado esperado"),
)


class PromptLibraryDialog(QDialog):
    def __init__(self, catalog, composer, parent=None):
        super().__init__(parent)
        self.catalog = catalog
        self.composer = composer
        from ui3.version import SHORT
        self.setWindowTitle(SHORT + " · Biblioteca de prompts")
        self.setMinimumSize(860, 580)
        self.setStyleSheet(f"QDialog {{ background: {BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        from ui3.version import EDITION_LABEL
        title = QLabel("BIBLIOTECA DE PROMPTS · " + EDITION_LABEL, self)
        title.setStyleSheet(
            f"color: {RED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 13pt; font-weight: bold; background: transparent;"
        )
        layout.addWidget(title)
        hint = QLabel(
            "Prompt común: texto de conversación, código y diagnóstico. "
            "Superprompt: estructura de trabajo. Nada se envía ni se guarda.",
            self,
        )
        hint.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.tabs = QTabWidget(self)
        self.tabs.setDocumentMode(True)
        layout.addWidget(self.tabs, 1)

        self.tabs.addTab(self._common_tab(), "PROMPT COMÚN")
        self.tabs.addTab(self._superprompt_tab(), "SUPERPROMPT")

        footer = QHBoxLayout()
        footer.addStretch(1)
        close = QPushButton("CERRAR", self)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        layout.addLayout(footer)

    # ------------------------------------------------------------------
    def _common_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QHBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(8)
        self.common_list = QListWidget(page)
        for item in self.catalog.common():
            entry = QListWidgetItem(f"{item['title']}  ·  {item['category']}")
            entry.setData(Qt.ItemDataRole.UserRole, item["text"])
            entry.setToolTip(item["text"])
            self.common_list.addItem(entry)
        self.common_list.itemClicked.connect(self._preview_common)
        self.common_list.itemDoubleClicked.connect(self._insert_common)
        layout.addWidget(self.common_list, 2)

        side = QWidget(page)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(5)
        side_layout.addWidget(self._caption("VISTA PREVIA"))
        self.common_preview = QPlainTextEdit(side)
        self.common_preview.setReadOnly(True)
        side_layout.addWidget(self.common_preview, 1)
        insert = QPushButton("INSERTAR EN EL COMPOSITOR", side)
        insert.clicked.connect(
            lambda: self._insert_text(self.common_preview.toPlainText(), False)
        )
        side_layout.addWidget(insert)
        layout.addWidget(side, 3)
        return page

    def _superprompt_tab(self) -> QWidget:
        page = QWidget(self)
        layout = QHBoxLayout(page)
        layout.setContentsMargins(4, 6, 4, 4)
        layout.setSpacing(8)

        library = QWidget(page)
        library_layout = QVBoxLayout(library)
        library_layout.setContentsMargins(0, 0, 0, 0)
        library_layout.setSpacing(5)
        library_layout.addWidget(self._caption("PERFILES FICTICIOS · SOLO LECTURA"))
        self.profile_list = QListWidget(library)
        for profile in self.catalog.profiles():
            entry = QListWidgetItem(
                f"{profile['label']}  ·  {profile['description']}")
            entry.setData(Qt.ItemDataRole.UserRole, profile["name"])
            self.profile_list.addItem(entry)
        self.profile_list.itemClicked.connect(self._preview_profile)
        library_layout.addWidget(self.profile_list, 1)
        load = QPushButton("CARGAR PERFIL EN EL COMPOSITOR", library)
        load.clicked.connect(self._load_profile)
        library_layout.addWidget(load)
        layout.addWidget(library, 1)

        editor = QWidget(page)
        editor_layout = QVBoxLayout(editor)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(4)
        editor_layout.addWidget(self._caption(
            "EDITOR ESTRUCTURADO · NO SOBRESCRIBE LOS ORIGINALES"))
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(3)
        self.fields: dict[str, QPlainTextEdit] = {}
        for key, label_text in SUPERPROMPT_FIELDS:
            if key == "title":
                field = QLineEdit(editor)
                field.setPlaceholderText("Título del superprompt")
                form.addRow(self._field_label(label_text), field)
                self.title_field = field
                continue
            field = QPlainTextEdit(editor)
            field.setFixedHeight(38)
            field.setPlaceholderText(f"{label_text}…")
            self.fields[key] = field
            form.addRow(self._field_label(label_text), field)
        editor_layout.addLayout(form, 1)

        preview_row = QHBoxLayout()
        preview_row.addStretch(1)
        preview = QPushButton("VISTA PREVIA", editor)
        preview.clicked.connect(self._preview_superprompt)
        preview_row.addWidget(preview)
        insert = QPushButton("INSERTAR", editor)
        insert.clicked.connect(self._insert_superprompt)
        preview_row.addWidget(insert)
        editor_layout.addLayout(preview_row)
        layout.addWidget(editor, 2)
        return page

    @staticmethod
    def _caption(text: str) -> QLabel:
        widget = QLabel(text)
        widget.setStyleSheet(
            f"color: {CYAN}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; font-weight: bold; background: transparent;"
        )
        return widget

    @staticmethod
    def _field_label(text: str) -> QLabel:
        widget = QLabel(text)
        widget.setStyleSheet(
            f"color: {MUTED}; font-family: 'DejaVu Sans Mono';"
            " font-size: 8pt; background: transparent;"
        )
        return widget

    # ------------------------------------------------------------------
    def _preview_common(self, item: QListWidgetItem) -> None:
        self.common_preview.setPlainText(
            str(item.data(Qt.ItemDataRole.UserRole) or ""))

    def _insert_common(self, item: QListWidgetItem) -> None:
        self._insert_text(str(item.data(Qt.ItemDataRole.UserRole) or ""), True)

    def _preview_profile(self, item: QListWidgetItem) -> None:
        name = str(item.data(Qt.ItemDataRole.UserRole) or "")
        content = self.catalog.read_profile(name)
        self.common_preview.setPlainText(
            content or "Perfil no disponible para lectura.")
        if content:
            self.tabs.setCurrentIndex(0)
            self.common_preview.setPlainText(
                f"# SUPERPROMPT · {name.upper()}\n\n{content}")

    def _load_profile(self) -> None:
        item = self.profile_list.currentItem()
        if item is None:
            return
        name = str(item.data(Qt.ItemDataRole.UserRole) or "")
        content = self.catalog.read_profile(name)
        if content:
            self._insert_text(
                f"# SUPERPROMPT · {name.upper()}\n\n{content}\n\n"
                "## INSTRUCCIÓN\n\n", False)

    def _preview_superprompt(self) -> None:
        text = self._build_superprompt()
        self.common_preview.setPlainText(text)
        self.tabs.setCurrentIndex(0)

    def _insert_superprompt(self) -> None:
        self._insert_text(self._build_superprompt(), True)

    def _build_superprompt(self) -> str:
        title = self.title_field.text().strip() or "Superprompt sin título"
        lines = [f"# SUPERPROMPT · {title}"]
        for key, label_text in SUPERPROMPT_FIELDS:
            if key == "title":
                continue
            value = self.fields[key].toPlainText().strip()
            lines.append(f"\n## {label_text}\n\n{value or '—'}")
        return "\n".join(lines)

    def _insert_text(self, text: str, replace: bool) -> None:
        if not text.strip() or self.composer is None:
            return
        if replace and not self.composer.text():
            self.composer.set_text(text)
        else:
            self.composer.append_text(text)
        self.accept()
