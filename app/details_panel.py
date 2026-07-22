"""Right-hand panel showing metadata for the current image."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .imaging import get_image_details, load_qimage


class DetailsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(220)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QLabel("Details")
        header.setObjectName("panelHeader")
        header.setContentsMargins(12, 10, 12, 10)
        root.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        root.addWidget(scroll, 1)

        container = QWidget()
        scroll.setWidget(container)
        self._body = QVBoxLayout(container)
        self._body.setContentsMargins(12, 12, 12, 12)
        self._body.setSpacing(12)
        self._body.setAlignment(Qt.AlignTop)

        self._preview = QLabel()
        self._preview.setAlignment(Qt.AlignCenter)
        self._preview.setMinimumHeight(150)
        self._preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._body.addWidget(self._preview)

        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(10)
        self._grid.setVerticalSpacing(6)
        self._grid.setColumnStretch(1, 1)
        self._body.addWidget(self._grid_host)

        self._placeholder = QLabel("No image selected")
        self._placeholder.setObjectName("muted")
        self._body.addWidget(self._placeholder)

        self.clear()

    def clear(self) -> None:
        self._preview.clear()
        self._preview.hide()
        self._clear_grid()
        self._grid_host.hide()
        self._placeholder.show()

    def show_details(self, path: Path) -> None:
        path = Path(path)
        self._placeholder.hide()

        image = load_qimage(path, 240)
        if not image.isNull():
            self._preview.setPixmap(QPixmap.fromImage(image))
            self._preview.show()
        else:
            self._preview.hide()

        self._clear_grid()
        for row, (label, value) in enumerate(get_image_details(path)):
            key = QLabel(label)
            key.setObjectName("detailKey")
            key.setAlignment(Qt.AlignRight | Qt.AlignTop)
            val = QLabel(str(value))
            val.setObjectName("detailValue")
            val.setWordWrap(True)
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self._grid.addWidget(key, row, 0)
            self._grid.addWidget(val, row, 1)
        self._grid_host.show()

    def _clear_grid(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
