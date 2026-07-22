"""Left-hand explorer: a VS Code-style file tree or a thumbnail grid.

Emits ``imageSelected(path)`` whenever the user picks an image in either view.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtGui import QIcon, QImage, QPixmap, QStandardItem, QStandardItemModel

try:  # QFileSystemModel moved to QtGui in Qt 6.
    from PySide6.QtGui import QFileSystemModel
except ImportError:  # pragma: no cover - older bindings
    from PySide6.QtWidgets import QFileSystemModel

from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QListView,
    QPushButton,
    QStackedWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from .imaging import SUPPORTED_EXTENSIONS, list_images
from .thumbnails import THUMB_SIZE, ThumbnailLoader

_PATH_ROLE = Qt.UserRole + 1


class ExplorerPanel(QWidget):
    imageSelected = Signal(str)
    sortChanged = Signal(str, bool)  # (field, ascending)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)
        self._folder: Path | None = None
        self._recursive = False
        self._item_by_path: dict[str, QStandardItem] = {}
        self._syncing = False
        self._sort_field = "name"
        self._sort_ascending = True

        self._loader = ThumbnailLoader(self)
        self._loader.thumbnailReady.connect(self._on_thumbnail)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- header with the two view-mode toggles ---------------------
        header = QWidget()
        header.setObjectName("panelHeaderBar")
        hbar = QHBoxLayout(header)
        hbar.setContentsMargins(8, 6, 8, 6)
        hbar.setSpacing(6)

        self._tree_btn = QPushButton("Tree")
        self._thumb_btn = QPushButton("Images")
        for btn in (self._tree_btn, self._thumb_btn):
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setObjectName("segBtn")
        group = QButtonGroup(self)
        group.setExclusive(True)
        group.addButton(self._tree_btn)
        group.addButton(self._thumb_btn)
        self._tree_btn.setChecked(True)
        hbar.addWidget(self._tree_btn)
        hbar.addWidget(self._thumb_btn)
        hbar.addStretch(1)

        self._sort_combo = QComboBox()
        self._sort_combo.setObjectName("sortCombo")
        self._sort_combo.setToolTip("Sort images and folders")
        self._sort_combo.setCursor(Qt.PointingHandCursor)
        for label, data in (
            ("Name ↑", ("name", True)),
            ("Name ↓", ("name", False)),
            ("Date ↑", ("date", True)),
            ("Date ↓", ("date", False)),
        ):
            self._sort_combo.addItem(label, data)
        self._sort_combo.currentIndexChanged.connect(self._on_sort_combo)
        hbar.addWidget(self._sort_combo)
        root.addWidget(header)

        # --- stacked views --------------------------------------------
        self._stack = QStackedWidget()
        root.addWidget(self._stack, 1)

        # Tree view (files + folders)
        self._fs_model = QFileSystemModel(self)
        name_filters = [f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS)]
        self._fs_model.setNameFilters(name_filters)
        self._fs_model.setNameFilterDisables(False)  # hide non-images, keep folders
        self._tree = QTreeView()
        self._tree.setModel(self._fs_model)
        self._tree.setHeaderHidden(True)
        for col in (1, 2, 3):  # size / type / date columns
            self._tree.hideColumn(col)
        self._tree.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._tree.setAnimated(True)
        self._tree.clicked.connect(self._on_tree_clicked)
        self._stack.addWidget(self._tree)

        # Thumbnail grid view
        self._thumb_model = QStandardItemModel(self)
        self._grid = QListView()
        self._grid.setModel(self._thumb_model)
        self._grid.setViewMode(QListView.IconMode)
        self._grid.setResizeMode(QListView.Adjust)
        self._grid.setMovement(QListView.Static)
        self._grid.setUniformItemSizes(True)
        self._grid.setIconSize(QPixmap(THUMB_SIZE, THUMB_SIZE).size())
        self._grid.setGridSize(QPixmap(THUMB_SIZE + 24, THUMB_SIZE + 34).size())
        self._grid.setSpacing(6)
        self._grid.setWordWrap(True)
        self._grid.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._grid.clicked.connect(self._on_grid_clicked)
        self._stack.addWidget(self._grid)

        self._tree_btn.clicked.connect(lambda: self.set_view_mode("tree"))
        self._thumb_btn.clicked.connect(lambda: self.set_view_mode("thumbnails"))

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def set_view_mode(self, mode: str) -> None:
        if mode == "thumbnails":
            self._thumb_btn.setChecked(True)
            self._stack.setCurrentWidget(self._grid)
        else:
            self._tree_btn.setChecked(True)
            self._stack.setCurrentWidget(self._tree)

    def view_mode(self) -> str:
        return "thumbnails" if self._stack.currentWidget() is self._grid else "tree"

    def set_sort(self, field: str, ascending: bool) -> None:
        """Set the sort from outside (e.g. restored config) without emitting."""
        self._sort_field = field if field in ("name", "date") else "name"
        self._sort_ascending = bool(ascending)
        self._sort_combo.blockSignals(True)
        self._sort_combo.setCurrentIndex(self._sort_index(field, ascending))
        self._sort_combo.blockSignals(False)
        self._apply_tree_sort()
        self.reload_thumbnails()

    def _sort_index(self, field: str, ascending: bool) -> int:
        for i in range(self._sort_combo.count()):
            if self._sort_combo.itemData(i) == (field, ascending):
                return i
        return 0

    def _on_sort_combo(self, _index: int) -> None:
        data = self._sort_combo.currentData()
        if not data:
            return
        self._sort_field, self._sort_ascending = data
        self._apply_tree_sort()
        self.reload_thumbnails()
        self.sortChanged.emit(self._sort_field, self._sort_ascending)

    def _apply_tree_sort(self) -> None:
        # QFileSystemModel columns: 0 = Name, 3 = Date Modified.
        column = 0 if self._sort_field == "name" else 3
        order = Qt.AscendingOrder if self._sort_ascending else Qt.DescendingOrder
        self._fs_model.sort(column, order)

    def set_folder(self, folder: Path, recursive: bool = False) -> None:
        self._folder = Path(folder)
        self._recursive = recursive

        root_index = self._fs_model.setRootPath(str(folder))
        self._tree.setRootIndex(root_index)
        self._apply_tree_sort()

        self.reload_thumbnails()

    def reload_thumbnails(self) -> None:
        self._loader.clear()
        self._thumb_model.clear()
        self._item_by_path.clear()
        if not self._folder:
            return
        for path in list_images(
            self._folder, self._recursive, self._sort_field, self._sort_ascending
        ):
            item = QStandardItem(path.name)
            item.setData(str(path), _PATH_ROLE)
            item.setEditable(False)
            item.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
            item.setToolTip(path.name)
            self._thumb_model.appendRow(item)
            self._item_by_path[str(path)] = item
            self._loader.request(str(path))

    def select_path(self, path: str) -> None:
        """Highlight *path* in whichever view is active, without re-emitting."""
        self._syncing = True
        try:
            index = self._fs_model.index(path)
            if index.isValid():
                self._tree.setCurrentIndex(index)
                self._tree.scrollTo(index)
            item = self._item_by_path.get(path)
            if item is not None:
                grid_index = self._thumb_model.indexFromItem(item)
                self._grid.setCurrentIndex(grid_index)
                self._grid.scrollTo(grid_index)
        finally:
            self._syncing = False

    def remove_path(self, path: str) -> None:
        """Drop a moved/removed image from the thumbnail grid."""
        item = self._item_by_path.pop(path, None)
        if item is not None:
            self._thumb_model.removeRow(item.row())

    # ------------------------------------------------------------------
    # internals
    # ------------------------------------------------------------------
    def _on_thumbnail(self, path: str, image: QImage) -> None:
        item = self._item_by_path.get(path)
        if item is None or image.isNull():
            return
        item.setIcon(QIcon(QPixmap.fromImage(image)))

    def _on_tree_clicked(self, index: QModelIndex) -> None:
        if self._syncing:
            return
        path = self._fs_model.filePath(index)
        if path and Path(path).is_file():
            self.imageSelected.emit(path)

    def _on_grid_clicked(self, index: QModelIndex) -> None:
        if self._syncing:
            return
        path = index.data(_PATH_ROLE)
        if path:
            self.imageSelected.emit(path)
