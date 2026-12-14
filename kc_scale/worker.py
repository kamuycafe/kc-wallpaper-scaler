from dataclasses import dataclass
from pathlib import Path
from threading import Event
import logging

from PySide6.QtCore import QThread, Signal

from .i18n import tr

from .background import Segmenter, compose_background, foreground
from .engine import Cancelled, check_cancel
from .imaging import TransparentJPEG, apply_stamp, check_memory, checked_size, export_image, final_size, fit_box, frame_image, open_image


@dataclass
class Job:
    source: Path
    key: tuple
    cache: Path
    normalized_crop: tuple | None
    background_key: tuple = ()


@dataclass
class Options:
    engine: object
    model: str
    factor: int
    crop_ratio: float | None
    resolution: int | str
    pixels: tuple
    stamp: object
    logo: object
    folder: Path
    format: str
    quality: int
    action: str
    exact_crop: bool = False
    background_mode: str = "original"
    background_color: str = "#FFFFFF"
    segmenter: Segmenter | None = None


class ExactCropTooLarge(ValueError):
    def __init__(self, available, requested):
        self.requested = requested
        super().__init__(
            tr("O recorte exato de %1 × %2 px não cabe na imagem de "
               "%3 × %4 px. Amplie a imagem ou use o modo proporcional.", *requested, *available)
        )


def exact_geometry(size, ratio, resolution, pixels, normalized):
    width, height = size
    if resolution == "custom":
        target = checked_size(*pixels)
    elif resolution:
        aspect = ratio if ratio is not None else width / height
        if aspect >= 1:
            target = checked_size(round(resolution * aspect), resolution)
        else:
            target = checked_size(resolution, round(resolution / aspect))
    else:
        target = final_size(fit_box(size, ratio), 0, pixels)
    crop_width, crop_height = target
    if crop_width > width or crop_height > height:
        raise ExactCropTooLarge(size, target)
    cx, cy = ((normalized[0] + normalized[2]) / 2, (normalized[1] + normalized[3]) / 2) if normalized else (.5, .5)
    left = max(0, min(width - crop_width, round(cx * width - crop_width / 2)))
    top = max(0, min(height - crop_height, round(cy * height - crop_height / 2)))
    return (left, top, left + crop_width, top + crop_height), target


def output_geometry(size, ratio, resolution, pixels, normalized=None, *, exact=False):
    if exact:
        return exact_geometry(size, ratio, resolution, pixels, normalized)
    if resolution == "custom":
        ratio = pixels[0] / pixels[1]
    width, height = size
    box = (tuple(axis * fraction for axis, fraction in zip(size * 2, normalized))
           if normalized else fit_box(size, ratio))
    box = (max(0, box[0]), max(0, box[1]), min(width, box[2]), min(height, box[3]))
    if resolution == "custom" and normalized:
        x0, y0, x1, y1 = box
        inset = fit_box((x1 - x0, y1 - y0), ratio)
        box = tuple(value + origin for value, origin in zip(inset, (x0, y0) * 2))
    return box, final_size(box, resolution, pixels)


class Worker(QThread):
    progress = Signal(int, int, int)
    item = Signal(object, str, str)
    summary = Signal(object)
    background_ready = Signal(object, object, object)
    jpeg_conflict = Signal()

    def __init__(self, jobs, options):
        super().__init__()
        self.jobs, self.options = jobs, options
        self.cancel = Event()

    def run(self):
        successes, failures, warnings = [], [], []
        for index, job in enumerate(self.jobs):
            try:
                check_cancel(self.cancel)
                self.progress.emit(index, 0, len(self.jobs))
                detail, warning = self.process(job, index)
                successes.append(detail)
                if warning:
                    warnings.append(warning)
                self.item.emit(job, "Concluído", detail)
            except Cancelled:
                self.item.emit(job, "Cancelado", "")
                break
            except Exception as error:
                if isinstance(error, TransparentJPEG):
                    self.jpeg_conflict.emit()
                logging.warning("Falha ao processar (%s)", type(error).__name__)
                failures.append(f"{job.source.name}: {error}")
                self.item.emit(job, "Falha", str(error))
            self.progress.emit(index, 100, len(self.jobs))
        self.summary.emit((successes, failures, warnings, self.cancel.is_set()))

    def process(self, job, index):
        options = self.options
        if job.key:
            source_stat = job.source.stat()
            if (source_stat.st_size, source_stat.st_mtime_ns) != job.key[1]:
                raise ValueError(tr("A origem mudou durante o processamento. Execute a operação novamente."))
        if options.factor != 1 and job.cache.is_file():
            image = open_image(job.cache)
        else:
            image = open_image(job.source)
            if options.factor != 1:
                image = options.engine.run(
                    image, options.model, options.factor, self.cancel,
                    lambda percent: self.progress.emit(index, min(95, percent), len(self.jobs)))
                temporary = job.cache.with_suffix(".tmp")
                try:
                    image.save(temporary, "PNG")
                    check_cancel(self.cancel)
                    temporary.replace(job.cache)
                finally:
                    temporary.unlink(missing_ok=True)
        if options.action == "preview":
            return job.source.name, ""
        warning = ""
        if options.action in ("final", "background"):
            box, size = output_geometry(image.size, options.crop_ratio, options.resolution,
                                        options.pixels, job.normalized_crop, exact=options.exact_crop)
            if size[0] > round(box[2] - box[0]) or size[1] > round(box[3] - box[1]):
                warning = tr("%1: recorte menor que %2 × %3 px.", job.source.name, *size)
            check_memory((size, 4 if options.background_mode != "original" else 2))
            image = image.crop(box) if options.exact_crop else frame_image(image, box, size)
            if options.background_mode != "original":
                if options.segmenter is None:
                    raise RuntimeError(tr("O componente opcional de fundo não está configurado."))
                self.progress.emit(index, 95, len(self.jobs))
                mask = options.segmenter.mask(image, self.cancel)
                check_cancel(self.cancel)
                if options.action == "background":
                    image.thumbnail((1600, 1600))
                    cutout = foreground(image, mask)
                    check_cancel(self.cancel)
                    self.background_ready.emit(job, image, cutout)
                    return job.source.name, warning
                cutout = foreground(image, mask, in_place=True)
                image = compose_background(cutout, options.background_mode, options.background_color)
            image = apply_stamp(image, options.stamp, options.logo)
        name = {"final": "kc", "original": "original"}.get(options.action, f"{options.factor}x")
        destination = export_image(image, job.source, options.folder, options.format,
                                   options.quality, lambda: check_cancel(self.cancel), name)
        return str(destination), warning
