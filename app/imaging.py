"""Image loading, listing and metadata helpers.

Everything that touches the filesystem or Pillow lives here so the UI code stays
focused on widgets. Image loading tries Qt's fast native readers first and falls
back to Pillow for anything Qt can't decode.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QImage, QImageReader

# Extensions we treat as sortable images. Qt handles most of these natively;
# Pillow covers the rest via the fallback loader below.
SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".jpe", ".png", ".gif", ".bmp", ".webp",
    ".tif", ".tiff", ".ico", ".ppm", ".pgm", ".pbm",
}


def is_image(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def list_images(
    folder: Path,
    recursive: bool = False,
    sort_field: str = "name",
    ascending: bool = True,
) -> list[Path]:
    """Return image files in *folder*, sorted by name or modified date.

    *sort_field* is ``"name"`` (natural, case-insensitive) or ``"date"`` (file
    modified time). *ascending* flips the order.
    """
    folder = Path(folder)
    if not folder.is_dir():
        return []
    walker = folder.rglob("*") if recursive else folder.glob("*")
    images = [p for p in walker if p.is_file() and is_image(p)]
    if sort_field == "date":
        images.sort(key=_safe_mtime)
    else:
        images.sort(key=lambda p: _natural_key(p.name))
    if not ascending:
        images.reverse()
    return images


def _safe_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _natural_key(name: str):
    """Sort key so 'img2' comes before 'img10'."""
    import re
    parts = re.split(r"(\d+)", name.lower())
    return [int(part) if part.isdigit() else part for part in parts]


def human_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def load_qimage(path: Path, max_edge: int | None = None) -> QImage:
    """Load *path* as a QImage, honoring EXIF orientation.

    When *max_edge* is given, the image is decoded already downscaled so its
    longest side is at most *max_edge* pixels (fast, low memory — great for
    thumbnails). Works from any thread (QImage, unlike QPixmap, is thread-safe).
    """
    path = Path(path)
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)  # apply EXIF orientation
    if max_edge:
        size = reader.size()
        if size.isValid() and (size.width() > max_edge or size.height() > max_edge):
            target = size.scaled(max_edge, max_edge, Qt.KeepAspectRatio)
            reader.setScaledSize(target)
    image = reader.read()
    if not image.isNull():
        return image

    # Fallback: Pillow can decode formats Qt's build may lack.
    try:
        from PIL import Image, ImageOps

        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            if max_edge:
                im.thumbnail((max_edge, max_edge))
            im = im.convert("RGBA")
            data = im.tobytes("raw", "RGBA")
            qimg = QImage(data, im.width, im.height, QImage.Format_RGBA8888)
            return qimg.copy()  # detach from the temporary buffer
    except Exception:
        return QImage()


def unique_destination(dest_dir: Path, name: str) -> Path:
    """Return a non-colliding path inside *dest_dir* for a file called *name*."""
    dest_dir = Path(dest_dir)
    target = dest_dir / name
    if not target.exists():
        return target
    stem, suffix = target.stem, target.suffix
    counter = 1
    while True:
        candidate = dest_dir / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def get_image_details(path: Path) -> list[tuple[str, str]]:
    """Return a list of (label, value) rows describing the image."""
    path = Path(path)
    rows: list[tuple[str, str]] = []
    try:
        st = path.stat()
        rows.append(("Name", path.name))
        rows.append(("Folder", str(path.parent)))
        rows.append(("Size", human_size(st.st_size)))
        rows.append(("Modified", _fmt_time(st.st_mtime)))
    except OSError:
        rows.append(("Name", path.name))

    try:
        from PIL import Image

        with Image.open(path) as im:
            rows.append(("Dimensions", f"{im.width} × {im.height} px"))
            rows.append(("Megapixels", f"{(im.width * im.height) / 1_000_000:.1f} MP"))
            rows.append(("Format", im.format or path.suffix.lstrip(".").upper()))
            rows.append(("Color mode", im.mode))
            rows.extend(_extract_exif(im))
    except Exception:
        rows.append(("Note", "Metadata unavailable"))
    return rows


def _fmt_time(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def _extract_exif(im) -> list[tuple[str, str]]:
    from PIL.ExifTags import TAGS

    try:
        exif = im.getexif()
    except Exception:
        return []
    if not exif:
        return []

    info: dict = {}
    for tag_id, value in exif.items():
        info[TAGS.get(tag_id, tag_id)] = value
    try:
        for tag_id, value in exif.get_ifd(0x8769).items():  # Exif sub-IFD
            info[TAGS.get(tag_id, tag_id)] = value
    except Exception:
        pass

    rows: list[tuple[str, str]] = []

    def add(label, key, fmt=str):
        if key in info and info[key] not in (None, ""):
            try:
                rows.append((label, fmt(info[key])))
            except Exception:
                pass

    add("Taken", "DateTimeOriginal")
    add("Camera", "Make")
    add("Model", "Model")
    add("Lens", "LensModel")
    add("Aperture", "FNumber", lambda v: f"f/{float(v):.1f}")
    add("Shutter", "ExposureTime", _fmt_shutter)
    add("ISO", "ISOSpeedRatings", lambda v: str(int(v)))
    add("Focal length", "FocalLength", lambda v: f"{float(v):.0f} mm")
    return rows


def _fmt_shutter(value) -> str:
    v = float(value)
    if v <= 0:
        return str(value)
    if v >= 1:
        return f"{v:.1f} s"
    return f"1/{round(1 / v)} s"
