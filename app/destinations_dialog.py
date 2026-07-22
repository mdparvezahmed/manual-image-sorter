"""Dialog to manage destination folders and how many buttons appear."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .config import Destination

_PATH_ROLE = Qt.UserRole + 1


class DestinationsDialog(QDialog):
    def __init__(self, destinations: list[Destination], visible_count: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Destination Folders")
        self.setMinimumSize(520, 420)

        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(
                "Folders images can be sorted into. Order sets the button order and "
                "number-key shortcuts (1–9)."
            )
        )

        body = QHBoxLayout()
        layout.addLayout(body, 1)

        self._list = QListWidget()
        self._list.setAlternatingRowColors(True)
        for dest in destinations:
            self._add_item(dest.name, dest.path)
        body.addWidget(self._list, 1)

        side = QVBoxLayout()
        side.setSpacing(6)
        body.addLayout(side)

        add_btn = QPushButton("Add…")
        rename_btn = QPushButton("Rename…")
        remove_btn = QPushButton("Remove")
        up_btn = QPushButton("Move Up")
        down_btn = QPushButton("Move Down")
        add_btn.clicked.connect(self._add)
        rename_btn.clicked.connect(self._rename)
        remove_btn.clicked.connect(self._remove)
        up_btn.clicked.connect(lambda: self._move(-1))
        down_btn.clicked.connect(lambda: self._move(1))
        for b in (add_btn, rename_btn, remove_btn, up_btn, down_btn):
            side.addWidget(b)
        side.addStretch(1)

        count_row = QHBoxLayout()
        count_row.addWidget(QLabel("Buttons shown on the bar:"))
        self._count_spin = QSpinBox()
        self._count_spin.setRange(1, 9)
        self._count_spin.setValue(max(1, min(9, visible_count)))
        count_row.addWidget(self._count_spin)
        count_row.addStretch(1)
        layout.addLayout(count_row)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    # ------------------------------------------------------------------
    def _add_item(self, name: str, path: str) -> QListWidgetItem:
        item = QListWidgetItem(f"{name}   —   {path}")
        item.setData(Qt.UserRole, name)
        item.setData(_PATH_ROLE, path)
        self._list.addItem(item)
        return item

    def _add(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose a destination folder")
        if not folder:
            return
        default_name = Path(folder).name or folder
        name, ok = QInputDialog.getText(
            self, "Button Name", "Label for this folder:", text=default_name
        )
        if not ok:
            return
        name = name.strip() or default_name
        item = self._add_item(name, folder)
        self._list.setCurrentItem(item)

    def _rename(self) -> None:
        item = self._list.currentItem()
        if not item:
            return
        current = item.data(Qt.UserRole)
        name, ok = QInputDialog.getText(self, "Rename", "New label:", text=current)
        if ok and name.strip():
            path = item.data(_PATH_ROLE)
            item.setData(Qt.UserRole, name.strip())
            item.setText(f"{name.strip()}   —   {path}")

    def _remove(self) -> None:
        row = self._list.currentRow()
        if row >= 0:
            self._list.takeItem(row)

    def _move(self, delta: int) -> None:
        row = self._list.currentRow()
        if row < 0:
            return
        new_row = row + delta
        if not (0 <= new_row < self._list.count()):
            return
        item = self._list.takeItem(row)
        self._list.insertItem(new_row, item)
        self._list.setCurrentRow(new_row)

    # ------------------------------------------------------------------
    def destinations(self) -> list[Destination]:
        result = []
        for i in range(self._list.count()):
            item = self._list.item(i)
            result.append(
                Destination(name=item.data(Qt.UserRole), path=item.data(_PATH_ROLE))
            )
        return result

    def visible_count(self) -> int:
        return self._count_spin.value()
