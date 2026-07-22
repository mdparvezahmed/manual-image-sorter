"""Center image viewer with a floating bottom control bar.

Bottom bar layout (top row floats above the bottom row, as requested):

    [ 1 Keep ] [ 2 Reject ] [ 3 Later ]  ( + )     <- destination buttons
              ◀      3 / 120      ▶                 <- navigation
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .flowlayout import FlowLayout
from .imaging import load_qimage


class _ImageLabel(QLabel):
    """A QLabel that always shows its pixmap scaled to fit, keeping aspect ratio."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(1, 1)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self._source: QPixmap | None = None
        self._placeholder = "Open a folder to start  (Ctrl+O)"
        self.setObjectName("imageStage")
        self.setText(self._placeholder)

    def set_source(self, pixmap: QPixmap | None) -> None:
        self._source = pixmap
        if pixmap is None or pixmap.isNull():
            self.setText(self._placeholder)
            self.setPixmap(QPixmap())
        else:
            self._rescale()

    def set_placeholder(self, text: str) -> None:
        self._placeholder = text
        if self._source is None:
            self.setText(text)

    def resizeEvent(self, event):
        self._rescale()
        super().resizeEvent(event)

    def _rescale(self) -> None:
        if self._source and not self._source.isNull():
            self.setPixmap(
                self._source.scaled(
                    self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )


class ViewerWidget(QWidget):
    navigatePrev = Signal()
    navigateNext = Signal()
    destinationClicked = Signal(int)   # index into the visible destinations
    configureRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dest_buttons: list[QPushButton] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._stage = _ImageLabel(self)
        layout.addWidget(self._stage)

        # The overlay is a child of the stage (not in a layout) so it floats
        # on top of the image and we position it by hand in resizeEvent.
        self._overlay = QFrame(self._stage)
        self._overlay.setObjectName("overlayBar")
        self._overlay.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        ov = QVBoxLayout(self._overlay)
        ov.setContentsMargins(14, 10, 14, 10)
        ov.setSpacing(8)

        # Row 1: destination buttons (+ configure button). A flow layout lets
        # buttons keep their full width and wrap to a new row instead of being
        # squeezed until the folder name is unreadable.
        self._dest_row = FlowLayout(hspacing=8, vspacing=8)
        ov.addLayout(self._dest_row)

        self._config_btn = QPushButton("＋ Folders")
        self._config_btn.setObjectName("configBtn")
        self._config_btn.setCursor(Qt.PointingHandCursor)
        self._config_btn.setToolTip("Choose destination folders (F)")
        self._config_btn.clicked.connect(self.configureRequested)

        # Row 2: navigation.
        nav = QHBoxLayout()
        nav.setSpacing(12)
        nav.setAlignment(Qt.AlignCenter)
        self._prev_btn = QPushButton("◀")
        self._next_btn = QPushButton("▶")
        for b in (self._prev_btn, self._next_btn):
            b.setObjectName("navBtn")
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(44, 36)
        self._prev_btn.setToolTip("Previous image (←)")
        self._next_btn.setToolTip("Next image (→)")
        self._prev_btn.clicked.connect(self.navigatePrev)
        self._next_btn.clicked.connect(self.navigateNext)

        self._pos_label = QLabel("0 / 0")
        self._pos_label.setObjectName("posLabel")
        self._pos_label.setAlignment(Qt.AlignCenter)
        self._pos_label.setMinimumWidth(90)

        nav.addWidget(self._prev_btn)
        nav.addWidget(self._pos_label)
        nav.addWidget(self._next_btn)
        ov.addLayout(nav)

        self.set_destinations([])

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def set_image(self, path: Path | None) -> None:
        if path is None:
            self._stage.set_source(None)
            return
        image = load_qimage(Path(path))
        if image.isNull():
            self._stage.set_placeholder(f"Cannot preview {Path(path).name}")
            self._stage.set_source(None)
        else:
            self._stage.set_source(QPixmap.fromImage(image))

    def set_placeholder(self, text: str) -> None:
        self._stage.set_placeholder(text)
        self._stage.set_source(None)

    def set_position(self, current: int, total: int) -> None:
        self._pos_label.setText(f"{current} / {total}")
        has_images = total > 0
        self._prev_btn.setEnabled(has_images and current > 1)
        self._next_btn.setEnabled(has_images and current < total)

    def set_destinations(self, names: list[str]) -> None:
        # Clear existing destination buttons.
        for btn in self._dest_buttons:
            self._dest_row.removeWidget(btn)
            btn.deleteLater()
        self._dest_buttons.clear()
        self._dest_row.removeWidget(self._config_btn)

        for i, name in enumerate(names):
            shortcut = f"{i + 1}  " if i < 9 else ""
            btn = QPushButton(f"{shortcut}{name}")
            btn.setObjectName("destBtn")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(38)
            btn.setMinimumWidth(64)
            btn.setToolTip(f"Move “{name}” — move image here" + (f"  (press {i + 1})" if i < 9 else ""))
            btn.clicked.connect(lambda _=False, idx=i: self.destinationClicked.emit(idx))
            self._dest_row.addWidget(btn)
            self._dest_buttons.append(btn)

        self._dest_row.addWidget(self._config_btn)
        self._reposition_overlay()

    def flash_destination(self, index: int) -> None:
        """Briefly highlight the button that just received an image."""
        if 0 <= index < len(self._dest_buttons):
            btn = self._dest_buttons[index]
            btn.setProperty("flash", True)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            from PySide6.QtCore import QTimer

            def reset():
                btn.setProperty("flash", False)
                btn.style().unpolish(btn)
                btn.style().polish(btn)

            QTimer.singleShot(220, reset)

    # ------------------------------------------------------------------
    # overlay positioning
    # ------------------------------------------------------------------
    def resizeEvent(self, event):
        self._reposition_overlay()
        super().resizeEvent(event)

    def _nav_min_width(self) -> int:
        return 44 + 44 + max(90, self._pos_label.sizeHint().width()) + 24

    def _reposition_overlay(self) -> None:
        stage_w = self._stage.width()
        stage_h = self._stage.height()

        # Prefer a width that fits all buttons on one row; otherwise use the
        # available width and let the flow layout wrap onto extra rows.
        ov_side_margins = 28  # 14px left + 14px right
        one_row = self._dest_row.single_row_width() + ov_side_margins
        desired = max(one_row, self._nav_min_width() + ov_side_margins)
        width = max(220, min(desired, stage_w - 24))

        height = self._overlay.heightForWidth(width)
        if height <= 0:
            height = self._overlay.sizeHint().height()

        x = (stage_w - width) // 2
        y = stage_h - height - 18
        self._overlay.setGeometry(x, max(8, y), width, height)
        self._overlay.raise_()
