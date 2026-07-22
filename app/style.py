"""Application stylesheet (a compact dark theme)."""

STYLESHEET = """
* { font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; }

QMainWindow, QWidget { background-color: #1e1e1e; color: #d4d4d4; }

QToolBar {
    background-color: #2d2d2d;
    border: none;
    padding: 4px 6px;
    spacing: 4px;
}
QToolBar QToolButton {
    color: #d4d4d4;
    padding: 5px 10px;
    border-radius: 5px;
}
QToolBar QToolButton:hover { background-color: #3a3d41; }
QToolBar QToolButton:checked { background-color: #0e639c; color: #ffffff; }

QSplitter::handle { background-color: #333333; }
QSplitter::handle:horizontal { width: 2px; }

#panelHeader, #panelHeaderBar {
    background-color: #252526;
    border-bottom: 1px solid #333333;
}
#panelHeader { font-weight: 600; color: #cccccc; }

/* segmented Tree / Images toggle */
#segBtn {
    background-color: #333333;
    color: #cccccc;
    border: 1px solid #3c3c3c;
    padding: 4px 12px;
    border-radius: 5px;
}
#segBtn:hover { background-color: #3a3d41; }
#segBtn:checked { background-color: #0e639c; color: #ffffff; border-color: #1177bb; }

#sortCombo {
    background-color: #333333;
    color: #dddddd;
    border: 1px solid #3c3c3c;
    border-radius: 5px;
    padding: 4px 6px 4px 10px;
    min-width: 76px;
}
#sortCombo:hover { background-color: #3a3d41; }
#sortCombo::drop-down { border: none; width: 18px; }
#sortCombo::down-arrow {
    image: none;
    width: 0; height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #b0b0b0;
    margin-right: 6px;
}
QComboBox QAbstractItemView {
    background-color: #2d2d2d;
    color: #dddddd;
    border: 1px solid #454545;
    selection-background-color: #0e639c;
    selection-color: #ffffff;
    outline: none;
}

QTreeView, QListView {
    background-color: #252526;
    border: none;
    outline: none;
}
QTreeView::item, QListView::item { padding: 3px; color: #cccccc; }
QTreeView::item:selected, QListView::item:selected {
    background-color: #094771;
    color: #ffffff;
}
QTreeView::item:hover, QListView::item:hover { background-color: #2a2d2e; }

#imageStage { background-color: #141414; color: #6a6a6a; font-size: 15px; }

/* floating control bar */
#overlayBar {
    background-color: rgba(37, 37, 38, 0.92);
    border: 1px solid #3c3c3c;
    border-radius: 14px;
}

#destBtn {
    background-color: #0e639c;
    color: #ffffff;
    border: none;
    padding: 10px 18px;
    border-radius: 9px;
    font-size: 15px;
    font-weight: 600;
}
#destBtn:hover { background-color: #1177bb; }
#destBtn:pressed { background-color: #0a4c78; }
#destBtn[flash="true"] { background-color: #2ea043; }

#configBtn {
    background-color: transparent;
    color: #bbbbbb;
    border: 1px dashed #5a5a5a;
    padding: 10px 16px;
    border-radius: 9px;
    font-size: 14px;
}
#configBtn:hover { background-color: #333333; color: #ffffff; }

#navBtn {
    background-color: #333333;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    font-size: 16px;
}
#navBtn:hover { background-color: #454545; }
#navBtn:disabled { background-color: #2a2a2a; color: #5a5a5a; }

#posLabel { color: #dddddd; font-size: 14px; font-weight: 600; }

#detailKey { color: #9a9a9a; }
#detailValue { color: #e6e6e6; }
#muted { color: #808080; }

QScrollBar:vertical { background: #1e1e1e; width: 12px; margin: 0; }
QScrollBar::handle:vertical {
    background: #424242; min-height: 24px; border-radius: 6px;
}
QScrollBar::handle:vertical:hover { background: #4f4f4f; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: #1e1e1e; height: 12px; }
QScrollBar::handle:horizontal { background: #424242; min-width: 24px; border-radius: 6px; }

QPushButton {
    background-color: #3a3d41;
    color: #ffffff;
    border: none;
    padding: 6px 12px;
    border-radius: 5px;
}
QPushButton:hover { background-color: #45494e; }

QSpinBox, QListWidget, QLineEdit {
    background-color: #3c3c3c;
    color: #ffffff;
    border: 1px solid #4a4a4a;
    border-radius: 4px;
    padding: 3px;
}
QListWidget { alternate-background-color: #333333; }
QLabel { color: #d4d4d4; }
QToolTip { background-color: #2d2d2d; color: #ffffff; border: 1px solid #454545; }
"""
