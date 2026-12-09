from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QLineEdit, QListWidget, QPlainTextEdit,
                            QPushButton, QVBoxLayout, QWidget)
from mosi_control.registry import REGISTRY


class CommandReference(QWidget):
    def __init__(self, console, parent=None):
        super().__init__(parent)
        self.console = console
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar comandos, sintaxis, alias…")
        self.category = QComboBox()
        self.category.addItems(["Todas"] + sorted({s.category for s in REGISTRY.values()}))
        row.addWidget(self.search, 1)
        row.addWidget(self.category)
        layout.addLayout(row)
        self.items = QListWidget()
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        layout.addWidget(self.items, 1)
        layout.addWidget(self.detail, 1)
        load = QPushButton("CARGAR COMANDO EN CONSOLA")
        load.clicked.connect(self.load)
        layout.addWidget(load)
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.items.currentTextChanged.connect(self.show_detail)
        self.refresh()

    def refresh(self):
        self.items.clear()
        query = self.search.text().casefold()
        for spec in REGISTRY.values():
            if (self.category.currentText() in ("Todas", spec.category)
                    and query in (spec.name + spec.description + " ".join(spec.aliases)).casefold()):
                self.items.addItem(spec.name)

    def show_detail(self, name):
        spec = REGISTRY.get(name)
        if spec:
            self.detail.setPlainText(f"{spec.syntax}\n{spec.description}\n"
                                     f"Alias: {', '.join(spec.aliases)}\n"
                                     f"Categoría: {spec.category}\nRequisitos: {spec.permissions}\n"
                                     f"Estado: {spec.availability}\nEjemplo: {spec.examples[0]}")

    def load(self):
        if self.items.currentItem():
            self.console.entry.setText("/" + self.items.currentItem().text())
            self.console.presentation.emit("dock")
            self.console.entry.setFocus()
