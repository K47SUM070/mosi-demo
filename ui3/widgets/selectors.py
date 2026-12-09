"""Deterministic pointer selection, including styled/native Qt popup views."""
from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QListView


class ReliableComboBox(QComboBox):
    selection_rejected = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        view = QListView(self)
        view.setUniformItemSizes(True)
        self.setView(view)
        view.viewport().installEventFilter(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumContentsLength(12)
        self.setMaxVisibleItems(15)
        self._popup_opened_by_click = False

    def showPopup(self):
        super().showPopup()
        self._popup_opened_by_click = True

    def hidePopup(self):
        super().hidePopup()
        self._popup_opened_by_click = False

    def eventFilter(self, watched, event):
        if watched is self.view().viewport() and event.type() == QEvent.Type.MouseButtonRelease:
            if event.button() == Qt.MouseButton.LeftButton:
                index = self.view().indexAt(event.position().toPoint())
                if index.isValid() and index.flags() & Qt.ItemFlag.ItemIsEnabled:
                    # Select item on click, then close popup
                    self.setCurrentIndex(index.row())
                    self.hidePopup()
                    self.activated.emit(index.row())
                    return True
                if index.isValid():
                    self.selection_rejected.emit(str(index.data(Qt.ItemDataRole.ToolTipRole) or "Opción bloqueada"))
                    return True
        # Handle click on combo box itself to toggle popup
        if watched is self and event.type() == QEvent.Type.MouseButtonRelease:
            if event.button() == Qt.MouseButton.LeftButton:
                if self.view().isVisible():
                    # Click on combo while popup open - close it
                    self.hidePopup()
                else:
                    # Click on combo while popup closed - open it
                    self.showPopup()
                return True
        return super().eventFilter(watched, event)
