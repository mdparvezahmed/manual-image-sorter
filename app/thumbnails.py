"""Off-thread thumbnail loading so large folders don't freeze the UI."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtGui import QImage

from .imaging import load_qimage

THUMB_SIZE = 160


class _TaskSignals(QObject):
    done = Signal(str, QImage)


class _ThumbTask(QRunnable):
    def __init__(self, path: str, signals: _TaskSignals):
        super().__init__()
        self._path = path
        self._signals = signals

    def run(self) -> None:
        image = load_qimage(Path(self._path), THUMB_SIZE)
        self._signals.done.emit(self._path, image)


class ThumbnailLoader(QObject):
    """Queue image paths; get ``thumbnailReady(path, QImage)`` back on the GUI thread."""

    thumbnailReady = Signal(str, QImage)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pool = QThreadPool(self)
        # Leave a couple of cores free so the UI stays responsive.
        self._pool.setMaxThreadCount(max(2, QThreadPool.globalInstance().maxThreadCount() - 2))
        self._signals = _TaskSignals()
        self._signals.done.connect(self.thumbnailReady)

    def request(self, path: str) -> None:
        self._pool.start(_ThumbTask(path, self._signals))

    def clear(self) -> None:
        """Drop queued (not-yet-started) tasks — used when switching folders."""
        self._pool.clear()
