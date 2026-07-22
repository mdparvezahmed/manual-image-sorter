# Smart Image Sorter

A fast, keyboard-friendly desktop app for triaging images into folders. Point it
at a folder, set up a few destination folders, then blast through your photos —
one click (or one number key) moves the current image into a folder and jumps to
the next one automatically.

Built with **PySide6 (Qt)**, **Pillow**, and **Send2Trash**.

---

## Features

- **Floating folder buttons** on a bar at the bottom of the image. Each button is
  named after a folder you chose — click one to **move** the current image there.
  Buttons keep their full width and **wrap onto extra rows** so long names are
  never truncated.
- **Auto-advance** — moving (or deleting) an image immediately shows the next one,
  so you keep a steady rhythm.
- **Left / Right navigation** buttons, plus arrow keys, to step through images.
- **Number-key shortcuts** (`1`–`9`) mapped to your folder buttons for maximum
  speed.
- **Choose how many folder buttons** appear on the bar (1–9).
- **Left panel like VS Code's explorer** — switch between a **file tree** and an
  **image (thumbnail) grid**. Thumbnails load off the UI thread so big folders
  stay responsive.
- **Sort** the panel and the image stream by **name** or **date**, **ascending**
  or **descending**, from the dropdown in the panel header.
- **Right panel** shows details for the current image: dimensions, megapixels,
  file size, format, and EXIF (camera, aperture, shutter, ISO, focal length, date
  taken…).
- **Delete** (`Del`) sends the current image to the **Recycle Bin** (recoverable),
  and auto-advances.
- **Undo** (`Ctrl+Z`) puts the last moved image back.
- **Remembers your session** — last folder, destination folders, sort choice, and
  view mode are saved automatically.

---

## Requirements

- **Python 3.12** (3.10+ should work; PySide6 wheels are used for 3.12)
- Dependencies (see [`requirements.txt`](requirements.txt)):
  - `PySide6` — Qt GUI framework
  - `Pillow` — image loading and EXIF metadata
  - `Send2Trash` — moves deleted files to the Recycle Bin

---

## Setup

The virtual environment and dependencies are already installed. To recreate them
from scratch:

```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
venv\Scripts\python.exe run.py
```

---

## How to use

1. **Open Folder** (`Ctrl+O`) — load the folder of images you want to sort.
2. **＋ Folders** (`F`) — add destination folders. For each, pick a folder and give
   it a short label. The **order** sets the button order and the number-key
   shortcuts, and you choose **how many** buttons appear on the bar.
3. Sort, fast:
   - Click a folder button, or press its number (`1`–`9`), to **move** the current
     image into that folder and advance to the next one.
   - `←` / `→` to move between images **without** sorting.
   - `Del` to send the current image to the **Recycle Bin**.
   - `Ctrl+Z` to **undo** the last move.
   - Use the **Sort** dropdown to reorder by name or date.
   - `Tab` toggles the left panel between **tree** and **thumbnail** views.

Destination folders are created automatically if they don't exist yet, and name
collisions are resolved (e.g. `photo (1).jpg`) so nothing is overwritten.

---

## Keyboard shortcuts

| Key         | Action                                |
| ----------- | ------------------------------------- |
| `Ctrl+O`    | Open folder                           |
| `F`         | Manage destination folders            |
| `1`–`9`     | Move image to folder button 1–9       |
| `←` / `→`   | Previous / next image                 |
| `Del`       | Send current image to the Recycle Bin |
| `Ctrl+Z`    | Undo last move                        |
| `Tab`       | Toggle tree / thumbnail view          |

---

## Supported formats

`.jpg` `.jpeg` `.png` `.gif` `.bmp` `.webp` `.tif` `.tiff` `.ico` `.ppm` `.pgm`
`.pbm`

Images are loaded with Qt's native readers (fast, EXIF-orientation aware) and fall
back to Pillow for anything Qt can't decode.

---

## Where settings are stored

Settings persist to a single JSON file so they survive restarts:

```
%LOCALAPPDATA%\ImageSorter\config.json
```

It records the last folder, destination folders, the visible-button count, sort
field/order, and the current view mode. Delete this file to reset the app to
defaults.

---

## Project layout

```
imagesorter/
├─ run.py                     # entry point (python run.py)
├─ requirements.txt
├─ README.md
├─ app/
│  ├─ main_window.py          # orchestration: sorting workflow, shortcuts, undo
│  ├─ viewer.py               # center image stage + floating control bar
│  ├─ flowlayout.py           # wrapping layout for the folder buttons
│  ├─ explorer_panel.py       # left panel: file tree / thumbnail grid + sort
│  ├─ details_panel.py        # right panel: image metadata
│  ├─ destinations_dialog.py  # add / rename / reorder destination folders
│  ├─ thumbnails.py           # off-thread thumbnail loader
│  ├─ imaging.py              # image loading, listing, sorting, metadata
│  ├─ config.py               # persisted settings (JSON)
│  └─ style.py                # dark-theme stylesheet
└─ venv/                      # virtual environment (not committed)
```

---

## Architecture notes

- **`MainWindow`** owns the working state (the folder, the image list, the current
  index, the undo stack) and connects the three panels together with Qt signals.
- **`ViewerWidget`** shows the current image scaled-to-fit and paints the floating
  control bar as an overlay that repositions itself on resize.
- **`ExplorerPanel`** wraps a `QFileSystemModel` tree and a thumbnail
  `QListView`, and emits `imageSelected` / `sortChanged` for the main window.
- **`imaging.list_images()`** is the single source of truth for ordering, so the
  tree, the thumbnail grid, and the arrow-key stream all stay in sync.

---

## Troubleshooting

- **A file won't preview** — the right panel still shows what metadata it can; the
  center shows "Cannot preview …". This usually means an unsupported/corrupt file.
- **Delete didn't go to the Recycle Bin** — if `Send2Trash` isn't available on the
  target volume, the app asks before permanently deleting.
- **Tree name order looks different from the thumbnails** — the tree uses Qt's
  file-system model (plain alphabetical), while the image stream uses natural
  numeric ordering (so `img2` comes before `img10`).
