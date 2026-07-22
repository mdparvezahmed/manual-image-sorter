"""Main window: wires the panels together and owns the sorting workflow."""

from __future__ import annotations

import shutil
from pathlib import Path

try:
    from send2trash import send2trash as _send2trash
except Exception:  # pragma: no cover - optional dependency
    _send2trash = None

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QWidget,
)

from .config import Config
from .destinations_dialog import DestinationsDialog
from .details_panel import DetailsPanel
from .explorer_panel import ExplorerPanel
from .imaging import list_images, unique_destination
from .style import STYLESHEET
from .viewer import ViewerWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Image Sorter")
        self.resize(1280, 800)
        self.setStyleSheet(STYLESHEET)

        self._config = Config.load()
        self._folder: Path | None = None
        self._images: list[Path] = []
        self._index: int = -1
        self._recursive: bool = self._config.recursive
        # Undo history of (original_path, moved_to_path).
        self._undo_stack: list[tuple[Path, Path]] = []

        self._build_ui()
        self._build_toolbar()
        self._build_shortcuts()
        self._refresh_destinations()

        # Restore last session's folder if it still exists.
        last = self._config.last_folder
        if last and Path(last).is_dir():
            self._load_folder(Path(last))
        else:
            self.viewer.set_position(0, 0)

    # ------------------------------------------------------------------
    # construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        self.explorer = ExplorerPanel()
        self.viewer = ViewerWidget()
        self.details = DetailsPanel()

        self.explorer.set_view_mode(self._config.left_view_mode)
        self.explorer.set_sort(self._config.sort_field, self._ascending())
        self.explorer.imageSelected.connect(self._on_image_selected)
        self.explorer.sortChanged.connect(self._on_sort_changed)
        self.viewer.navigatePrev.connect(self._prev)
        self.viewer.navigateNext.connect(self._next)
        self.viewer.destinationClicked.connect(self._move_current_to)
        self.viewer.configureRequested.connect(self._manage_destinations)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self.explorer)
        splitter.addWidget(self.viewer)
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([260, 760, 260])
        splitter.setCollapsible(1, False)
        self.setCentralWidget(splitter)

    def _build_toolbar(self) -> None:
        tb = self.addToolBar("Main")
        tb.setMovable(False)

        open_act = QAction("📂  Open Folder", self)
        open_act.setShortcut(QKeySequence.Open)  # Ctrl+O
        open_act.triggered.connect(self._open_folder)
        tb.addAction(open_act)

        dest_act = QAction("＋  Folders", self)
        dest_act.setShortcut(QKeySequence("F"))
        dest_act.triggered.connect(self._manage_destinations)
        tb.addAction(dest_act)

        tb.addSeparator()

        self._undo_act = QAction("↩  Undo Move", self)
        self._undo_act.setShortcut(QKeySequence.Undo)  # Ctrl+Z
        self._undo_act.triggered.connect(self._undo)
        self._undo_act.setEnabled(False)
        tb.addAction(self._undo_act)

        self._delete_act = QAction("🗑  Delete", self)
        self._delete_act.setShortcut(QKeySequence.Delete)  # Del
        self._delete_act.setToolTip("Send the current image to the Recycle Bin (Del)")
        self._delete_act.triggered.connect(self._delete_current)
        tb.addAction(self._delete_act)

        tb.addSeparator()

        view_act = QAction("🗂  Toggle Tree / Images", self)
        view_act.setShortcut(QKeySequence("Tab"))
        view_act.triggered.connect(self._toggle_view)
        tb.addAction(view_act)

        self._recursive_act = QAction("⧉  Include Subfolders", self)
        self._recursive_act.setCheckable(True)
        self._recursive_act.setChecked(self._recursive)
        self._recursive_act.toggled.connect(self._toggle_recursive)
        tb.addAction(self._recursive_act)

    def _build_shortcuts(self) -> None:
        # Arrow keys navigate the image stream.
        for seq, slot in ((Qt.Key_Left, self._prev), (Qt.Key_Right, self._next)):
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(slot)
        # Number keys 1–9 move to that destination button.
        for i in range(9):
            sc = QShortcut(QKeySequence(str(i + 1)), self)
            sc.activated.connect(lambda idx=i: self._move_current_to(idx))

    # ------------------------------------------------------------------
    # folder loading & navigation
    # ------------------------------------------------------------------
    def _open_folder(self) -> None:
        start = str(self._folder) if self._folder else str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Open image folder", start)
        if folder:
            self._load_folder(Path(folder))

    def _load_folder(self, folder: Path) -> None:
        self._folder = folder
        self._undo_stack.clear()
        self._update_undo_action()
        self.explorer.set_folder(folder, self._recursive)
        self._images = list_images(
            folder, self._recursive, self._config.sort_field, self._ascending()
        )
        self._index = 0 if self._images else -1
        self._show_current()
        self._config.last_folder = str(folder)
        self._save_config()

    def _reload_images(self, select: Path | None = None) -> None:
        if not self._folder:
            return
        self._images = list_images(
            self._folder, self._recursive, self._config.sort_field, self._ascending()
        )
        self.explorer.reload_thumbnails()
        if select is not None and select in self._images:
            self._index = self._images.index(select)
        else:
            self._index = min(self._index, len(self._images) - 1)
        self._show_current()

    def _show_current(self) -> None:
        if not self._images or not (0 <= self._index < len(self._images)):
            self.viewer.set_image(None)
            if self._folder:
                self.viewer.set_placeholder("All images sorted — nice work! 🎉")
            self.viewer.set_position(0, 0)
            self.details.clear()
            self._update_title()
            return
        path = self._images[self._index]
        self.viewer.set_image(path)
        self.viewer.set_position(self._index + 1, len(self._images))
        self.details.show_details(path)
        self.explorer.select_path(str(path))
        self._update_title()

    def _prev(self) -> None:
        if self._images and self._index > 0:
            self._index -= 1
            self._show_current()

    def _next(self) -> None:
        if self._images and self._index < len(self._images) - 1:
            self._index += 1
            self._show_current()

    def _on_image_selected(self, path: str) -> None:
        p = Path(path)
        if p in self._images:
            self._index = self._images.index(p)
            self._show_current()
        else:
            # An image outside the working set (e.g. a subfolder in tree view):
            # preview it without disturbing the sort queue.
            self.viewer.set_image(p)
            self.details.show_details(p)

    # ------------------------------------------------------------------
    # sorting (move) & undo
    # ------------------------------------------------------------------
    def _visible_destinations(self):
        return self._config.destinations[: self._config.visible_dest_count]

    def _move_current_to(self, dest_index: int) -> None:
        if not self._images or not (0 <= self._index < len(self._images)):
            return
        visible = self._visible_destinations()
        if not (0 <= dest_index < len(visible)):
            return
        dest = visible[dest_index]
        dest_dir = Path(dest.path)
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(self, "Move failed", f"Cannot use folder:\n{exc}")
            return

        src = self._images[self._index]
        if not src.exists():
            self._drop_current()
            return

        target = unique_destination(dest_dir, src.name)
        try:
            shutil.move(str(src), str(target))
        except (OSError, shutil.Error) as exc:
            QMessageBox.warning(self, "Move failed", f"Could not move file:\n{exc}")
            return

        self._undo_stack.append((src, target))
        self._update_undo_action()
        self.explorer.remove_path(str(src))
        self.viewer.flash_destination(dest_index)
        # Auto-advance: dropping the current image slides the next one into place.
        self._drop_current()

    def _drop_current(self) -> None:
        if 0 <= self._index < len(self._images):
            self._images.pop(self._index)
        if self._index >= len(self._images):
            self._index = len(self._images) - 1
        self._show_current()

    def _delete_current(self) -> None:
        if not self._images or not (0 <= self._index < len(self._images)):
            return
        src = self._images[self._index]
        if not src.exists():
            self.explorer.remove_path(str(src))
            self._drop_current()
            return

        if _send2trash is not None:
            try:
                _send2trash(str(src))
            except Exception as exc:  # send2trash raises its own error types
                QMessageBox.warning(
                    self, "Delete failed", f"Could not move to Recycle Bin:\n{exc}"
                )
                return
        else:
            # No Recycle Bin support available — confirm before erasing for good.
            reply = QMessageBox.question(
                self,
                "Delete permanently?",
                f"Recycle Bin support isn't available.\n\n"
                f"Permanently delete “{src.name}”? This cannot be undone.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return
            try:
                src.unlink()
            except OSError as exc:
                QMessageBox.warning(self, "Delete failed", f"Could not delete file:\n{exc}")
                return

        self.explorer.remove_path(str(src))
        # Auto-advance, same as a move.
        self._drop_current()

    def _undo(self) -> None:
        if not self._undo_stack:
            return
        original, moved = self._undo_stack.pop()
        self._update_undo_action()
        if not moved.exists():
            QMessageBox.information(
                self, "Nothing to undo", "The moved file is no longer where it was put."
            )
            return
        restore = original if not original.exists() else unique_destination(
            original.parent, original.name
        )
        try:
            shutil.move(str(moved), str(restore))
        except (OSError, shutil.Error) as exc:
            QMessageBox.warning(self, "Undo failed", f"Could not restore file:\n{exc}")
            return
        self._reload_images(select=restore)

    # ------------------------------------------------------------------
    # destinations & views
    # ------------------------------------------------------------------
    def _manage_destinations(self) -> None:
        dlg = DestinationsDialog(
            self._config.destinations, self._config.visible_dest_count, self
        )
        if dlg.exec():
            self._config.destinations = dlg.destinations()
            self._config.visible_dest_count = dlg.visible_count()
            self._refresh_destinations()
            self._save_config()

    def _refresh_destinations(self) -> None:
        self.viewer.set_destinations([d.name for d in self._visible_destinations()])

    def _ascending(self) -> bool:
        return self._config.sort_order != "desc"

    def _on_sort_changed(self, field: str, ascending: bool) -> None:
        self._config.sort_field = field
        self._config.sort_order = "asc" if ascending else "desc"
        self._reorder_images()
        self._save_config()

    def _reorder_images(self) -> None:
        """Re-sort the working set, keeping the current image in view."""
        if not self._folder:
            return
        current = (
            self._images[self._index]
            if 0 <= self._index < len(self._images)
            else None
        )
        self._images = list_images(
            self._folder, self._recursive, self._config.sort_field, self._ascending()
        )
        if current is not None and current in self._images:
            self._index = self._images.index(current)
        else:
            self._index = 0 if self._images else -1
        self._show_current()

    def _toggle_view(self) -> None:
        mode = "thumbnails" if self.explorer.view_mode() == "tree" else "tree"
        self.explorer.set_view_mode(mode)
        self._config.left_view_mode = mode
        self._save_config()

    def _toggle_recursive(self, checked: bool) -> None:
        self._recursive = checked
        self._config.recursive = checked
        if self._folder:
            self._load_folder(self._folder)
        self._save_config()

    # ------------------------------------------------------------------
    # misc
    # ------------------------------------------------------------------
    def _update_undo_action(self) -> None:
        self._undo_act.setEnabled(bool(self._undo_stack))

    def _update_title(self) -> None:
        base = "Smart Image Sorter"
        if self._folder:
            remaining = len(self._images)
            self.setWindowTitle(f"{base}  —  {self._folder.name}  ({remaining} left)")
        else:
            self.setWindowTitle(base)

    def _save_config(self) -> None:
        self._config.save()

    def closeEvent(self, event):
        self._save_config()
        super().closeEvent(event)
