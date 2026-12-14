from dataclasses import dataclass, field
import logging
from pathlib import Path
from threading import Event

from PIL import Image, ImageOps
from PySide6.QtCore import QThread

from .imaging import LANCZOS, image_source
from .i18n import tr

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
PREVIEW_EDGE = 3200
THUMB_EDGE = 96


@dataclass
class ImportedImage:
    path: Path
    size: tuple
    signature: tuple
    thumbnail: Image.Image
    preview: Image.Image | None


@dataclass
class ImportResult:
    images: list[ImportedImage] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    duplicates: int = 0
    ignored: int = 0
    folder_error: str = ""


def read_thumbnail(path, prepare_preview):
    edge = PREVIEW_EDGE if prepare_preview else THUMB_EDGE
    with image_source(path) as source:
        width, height = source.size
        if source.getexif().get(274) in (5, 6, 7, 8):
            width, height = height, width
        source.draft("RGB", (edge, edge))
        reduced = ImageOps.exif_transpose(source)
        if reduced.mode in ("1", "P"):
            reduced = reduced.convert("RGBA")
        reduced.thumbnail((edge, edge), LANCZOS, reducing_gap=2.0)
        reduced = reduced.convert("RGBA")
    preview = reduced if prepare_preview else None
    if preview is not None:
        reduced = preview.copy()
        reduced.thumbnail((THUMB_EDGE, THUMB_EDGE), LANCZOS)
    return (width, height), reduced, preview


class ImportWorker(QThread):
    def __init__(self, known, prepare_preview, *, paths=(), folder=None):
        super().__init__()
        self.known = set(known)
        self.paths = paths
        self.folder = folder
        self.prepare_preview = prepare_preview
        self.cancel = Event()
        self.result = ImportResult()

    def scan_folder(self):
        paths = []
        for path in self.folder.iterdir():
            if self.cancel.is_set():
                break
            if path.info.is_file():
                if path.suffix.lower() in IMAGE_SUFFIXES:
                    paths.append(path)
                else:
                    self.result.ignored += 1
        return sorted(paths)

    def run(self):
        try:
            paths = self.scan_folder() if self.folder is not None else self.paths
        except OSError as error:
            logging.warning("Falha ao ler pasta de importação (%s)", type(error).__name__)
            self.result.folder_error = str(error)
            return
        for filename in paths:
            if self.cancel.is_set():
                break
            try:
                path = Path(filename).resolve(strict=True)
                if path in self.known:
                    self.result.duplicates += 1
                    continue
                stat = path.stat()
                size, thumbnail, preview = read_thumbnail(path, self.prepare_preview and not self.result.images)
                self.result.images.append(ImportedImage(path, size, (stat.st_size, stat.st_mtime_ns),
                                                        thumbnail, preview))
                self.known.add(path)
            except Exception as error:
                logging.warning("Falha ao importar (%s)", type(error).__name__)
                detail = tr("Imagem inválida ou ilegível.") if isinstance(error, OSError) else str(error)
                self.result.errors.append(f"{Path(filename).name}: {detail}")
