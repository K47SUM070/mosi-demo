"""Panel de Memoria Local MOSI 3.2 — CRUD notas con SQLite + FTS5."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QHBoxLayout, QInputDialog, QLineEdit, QListWidget, QListWidgetItem,
    QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from mosi_data.database import db
from ui3.theme import (
    AMBER, BG, BG_DEEP, BORDER, BORDER_SOFT, CYAN, DIM, GREEN, MUTED,
    PANEL, PANEL_ALT, RED, RED_DARK, TEXT, WHITE, font,
)
from ui3.widgets.common import TechPanel, label
from ui3.widgets.prompt_library import PromptLibraryDialog


class NoteEditor(QWidget):
    """Editor de nota individual."""

    saved = pyqtSignal(int)  # note_id
    deleted = pyqtSignal(int)
    cancelled = pyqtSignal()

    def __init__(self, note_id: int | None = None, parent=None):
        super().__init__(parent)
        self.note_id = note_id
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(6)

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("Título de la nota")
        self.title_edit.setStyleSheet(
            f"QLineEdit {{ background: {BG}; border: 1px solid {BORDER}; "
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 10pt; padding: 4px; }}"
        )
        toolbar.addWidget(self.title_edit, 1)

        self.category_combo = QComboBox()
        self.category_combo.setEditable(True)
        self.category_combo.setFont(font(8))
        self.category_combo.addItems(["general", "proyecto", "investigación", "tarea", "referencia", "idea"])
        toolbar.addWidget(self.category_combo)

        self.save_btn = QPushButton("GUARDAR")
        self.save_btn.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED}; "
            f"color: {WHITE}; padding: 4px 12px; font-family: 'DejaVu Sans Mono'; }}"
        )
        self.save_btn.clicked.connect(self._save)
        toolbar.addWidget(self.save_btn)

        self.delete_btn = QPushButton("ELIMINAR")
        self.delete_btn.setStyleSheet(
            f"QPushButton {{ background: {PANEL}; border: 1px solid {BORDER}; "
            f"color: {RED}; padding: 4px 12px; font-family: 'DejaVu Sans Mono'; }}"
        )
        self.delete_btn.clicked.connect(self._delete)
        toolbar.addWidget(self.delete_btn)

        self.cancel_btn = QPushButton("CANCELAR")
        self.cancel_btn.clicked.connect(self.cancelled.emit)
        toolbar.addWidget(self.cancel_btn)

        layout.addLayout(toolbar)

        # Tags
        tags_row = QHBoxLayout()
        tags_row.addWidget(label("Tags:", MUTED, 8))
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("tag1, tag2, tag3 (separados por coma)")
        tags_row.addWidget(self.tags_edit)
        layout.addLayout(tags_row)

        # Contenido
        self.content_edit = QPlainTextEdit()
        self.content_edit.setPlaceholderText("Contenido de la nota (Markdown soportado)...")
        self.content_edit.setStyleSheet(
            f"QPlainTextEdit {{ background: {BG}; border: 1px solid {BORDER_SOFT}; "
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; padding: 6px; }}"
        )
        layout.addWidget(self.content_edit, 1)

        if note_id:
            self._load(note_id)

    def _load(self, note_id: int):
        note = db.get_note(note_id)
        if note:
            self.title_edit.setText(note["title"])
            self.content_edit.setPlainText(note["content"])
            self.category_combo.setCurrentText(note["category"])
            import json
            tags = json.loads(note["tags"])
            self.tags_edit.setText(", ".join(tags))

    def _save(self):
        title = self.title_edit.text().strip()
        content = self.content_edit.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Validación", "El título es obligatorio.")
            return
        category = self.category_combo.currentText().strip() or "general"
        tags = [t.strip() for t in self.tags_edit.text().split(",") if t.strip()]

        if self.note_id:
            db.update_note(self.note_id, title=title, content=content, category=category, tags=tags)
            self.saved.emit(self.note_id)
        else:
            note_id = db.create_note(title, content, category, tags)
            self.note_id = note_id
            self.saved.emit(note_id)

    def _delete(self):
        if self.note_id:
            reply = QMessageBox.question(
                self, "Confirmar eliminación",
                "¿Eliminar esta nota permanentemente?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_note(self.note_id, confirm=True)
                self.deleted.emit(self.note_id)


class NoteListItem(QListWidgetItem):
    """Item de lista de nota con datos completos."""

    def __init__(self, note: dict):
        super().__init__()
        self.note_data = note
        self.setText(f"{note['title']}  ·  {note['category']}")
        import json
        tags = json.loads(note["tags"])
        if tags:
            self.setText(self.text() + f"  ·  {', '.join(tags)}")
        self.setToolTip(note["content"][:200] + ("..." if len(note["content"]) > 200 else ""))


class MemoryPanel(QWidget):
    """Panel principal de Memoria Local."""

    note_selected = pyqtSignal(dict)  # note data

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        toolbar.setSpacing(6)

        toolbar.addWidget(label("MEMORIA LOCAL", RED, 9, bold=True))
        toolbar.addStretch(1)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar notas... (Enter para buscar)")
        self.search_input.setFixedWidth(200)
        self.search_input.setStyleSheet(
            f"QLineEdit {{ background: {BG}; border: 1px solid {BORDER}; "
            f"color: {WHITE}; font-family: 'DejaVu Sans Mono'; font-size: 8pt; padding: 2px 6px; }}"
        )
        self.search_input.returnPressed.connect(self._search)
        toolbar.addWidget(self.search_input)

        self.category_filter = QComboBox()
        self.category_filter.setFont(font(7))
        self.category_filter.addItem("Todas las categorías", "")
        self.category_filter.currentIndexChanged.connect(self._filter_category)
        toolbar.addWidget(self.category_filter)

        self.new_btn = QPushButton("NUEVA NOTA")
        self.new_btn.setStyleSheet(
            f"QPushButton {{ background: {RED_DARK}; border: 1px solid {RED}; "
            f"color: {WHITE}; padding: 3px 10px; font-family: 'DejaVu Sans Mono'; font-size: 8pt; }}"
        )
        self.new_btn.clicked.connect(self._new_note)
        toolbar.addWidget(self.new_btn)

        layout.addLayout(toolbar)

        # Splitter: lista | editor
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        layout.addWidget(self.splitter, 1)

        # Lista de notas
        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(
            f"QListWidget {{ background: {BG}; border: 1px solid {BORDER_SOFT}; "
            f"color: {TEXT}; font-family: 'DejaVu Sans Mono'; font-size: 9pt; }}"
        )
        self.list_widget.itemClicked.connect(self._on_item_clicked)
        self.list_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_widget.customContextMenuRequested.connect(self._show_context_menu)
        self.splitter.addWidget(self.list_widget)

        # Editor (inicialmente oculto)
        self.editor = NoteEditor()
        self.editor.saved.connect(self._on_saved)
        self.editor.deleted.connect(self._on_deleted)
        self.editor.cancelled.connect(self._hide_editor)
        self.splitter.addWidget(self.editor)
        self.splitter.setSizes([300, 0])  # Editor oculto inicialmente

        # Status bar
        self.status_label = label("0 notas", MUTED, 7)
        layout.addWidget(self.status_label)

        self._refresh_categories()
        self._load_notes()

    def _refresh_categories(self):
        cats = db.get_categories()
        current = self.category_filter.currentData()
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("Todas las categorías", "")
        for cat in sorted(cats):
            self.category_filter.addItem(cat, cat)
        if current:
            idx = self.category_filter.findData(current)
            if idx >= 0:
                self.category_filter.setCurrentIndex(idx)
        self.category_filter.blockSignals(False)

    def _load_notes(self, category: str | None = None, search: str | None = None):
        self.list_widget.clear()
        if search:
            notes = db.search_notes(search)
        elif category:
            notes = db.list_notes(category=category)
        else:
            notes = db.list_notes()
        for note in notes:
            self.list_widget.addItem(NoteListItem(note))
        self.status_label.setText(f"{len(notes)} notas")

    def _on_item_clicked(self, item: NoteListItem):
        self.editor.note_id = item.note_data["id"]
        self.editor._load(item.note_data["id"])
        self.splitter.setSizes([300, 400])

    def _new_note(self):
        self.editor = NoteEditor()  # Nuevo editor limpio
        self.editor.saved.connect(self._on_saved)
        self.editor.deleted.connect(self._on_deleted)
        self.editor.cancelled.connect(self._hide_editor)
        # Reemplazar en splitter
        old_editor = self.splitter.widget(1)
        if old_editor:
            old_editor.deleteLater()
        self.splitter.insertWidget(1, self.editor)
        self.splitter.setSizes([300, 400])

    def _hide_editor(self):
        self.splitter.setSizes([self.width(), 0])

    def _on_saved(self, note_id: int):
        self._refresh_categories()
        self._load_notes(category=self.category_filter.currentData() or None)
        self.splitter.setSizes([300, 0])

    def _on_deleted(self, note_id: int):
        self._refresh_categories()
        self._load_notes(category=self.category_filter.currentData() or None)
        self.splitter.setSizes([self.width(), 0])

    def _search(self):
        query = self.search_input.text().strip()
        self._load_notes(search=query if query else None)

    def _filter_category(self):
        cat = self.category_filter.currentData()
        self._load_notes(category=cat if cat else None)

    def _show_context_menu(self, pos):
        item = self.list_widget.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; color: {TEXT}; }}
            QMenu::item:selected {{ background: {RED_DARK}; color: {WHITE}; }}
        """)
        edit_action = menu.addAction("Editar")
        delete_action = menu.addAction("Eliminar")
        export_action = menu.addAction("Exportar (MD)")
        action = menu.exec(self.list_widget.mapToGlobal(pos))
        if action == edit_action:
            self._on_item_clicked(item)
        elif action == delete_action:
            reply = QMessageBox.question(
                self, "Confirmar", "¿Eliminar esta nota?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                db.delete_note(item.note_data["id"], confirm=True)
                self._load_notes(category=self.category_filter.currentData() or None)
        elif action == export_action:
            self._export_note(item.note_data)

    def _export_note(self, note: dict):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar nota", f"{note['title']}.md",
            "Markdown (*.md);;JSON (*.json);;Texto (*.txt)"
        )
        if path:
            try:
                if path.endswith(".json"):
                    import json
                    content = json.dumps(note, ensure_ascii=False, indent=2)
                elif path.endswith(".md"):
                    content = f"# {note['title']}\n\n**Categoría:** {note['category']}\n**Tags:** {note['tags']}\n**Creado:** {note['created_at']}\n\n---\n\n{note['content']}"
                else:
                    content = note['content']
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                QMessageBox.information(self, "Exportado", f"Nota exportada a:\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar: {e}")