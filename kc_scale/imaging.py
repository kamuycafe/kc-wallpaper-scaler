from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import os
import tempfile

from PIL import Image, ImageChops, ImageColor, ImageFilter, ImageOps

from .i18n import tr

LANCZOS = Image.Resampling.LANCZOS
FORMATS = {"PNG": ".png", "WebP": ".webp", "JPEG": ".jpg"}
MAX_PIXELS = 100_000_000


def checked_size(width, height):
    if min(width, height) < 1 or width * height > MAX_PIXELS:
        raise ValueError(tr("Dimensões inválidas ou acima de 100 megapixels."))
    return width, height


def estimated_image_bytes(size, copies=1):
    return 4 * copies * checked_size(*size)[0] * size[1]


def check_memory(*buffers):
    if os.name != "nt":
        return
    import ctypes

    # GlobalMemoryStatusEx returns physical availability and remaining commit.
    status = (ctypes.c_ulonglong * 8)()
    status[0] = ctypes.sizeof(status)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        available = min(status[2], status[4])
        if sum(estimated_image_bytes(size, copies) for size, copies in buffers) > available:
            raise ValueError(tr("Memória disponível insuficiente para esta operação."))


@contextmanager
def image_source(path):
    try:
        with Image.open(path, formats=["PNG", "JPEG", "WEBP"]) as source:
            checked_size(*source.size)
            check_memory((source.size, 3))
            yield source
    except Image.DecompressionBombError as error:
        raise ValueError(tr("Dimensões inválidas ou acima de 100 megapixels.")) from error
    except MemoryError as error:
        raise ValueError(tr("Memória disponível insuficiente para esta operação.")) from error


def open_image(path):
    with image_source(path) as source:
        image = ImageOps.exif_transpose(source)
        return image.convert("RGBA")


def fit_box(size, ratio):
    width, height = size
    if ratio is None:
        return (0, 0, width, height)
    crop_width = min(width, height * ratio)
    crop_height = crop_width / ratio
    left, top = (width - crop_width) / 2, (height - crop_height) / 2
    return left, top, left + crop_width, top + crop_height


def normalized_box(box, size):
    width, height = size
    return tuple(value / axis for value, axis in zip(box, (width, height) * 2))


def final_size(box, resolution, pixels):
    width, height = box[2] - box[0], box[3] - box[1]
    if resolution == "custom":
        return checked_size(*pixels)
    scale = resolution / min(width, height) if resolution else 1
    return checked_size(max(1, round(width * scale)), max(1, round(height * scale)))


def frame_image(image, box, size):
    if box == (0, 0, *image.size) and size == image.size:
        return image
    return image.resize(size, LANCZOS, box=box)


@dataclass(frozen=True)
class Stamp:
    name: str
    logo: str
    enabled: bool = True
    position: int = 8
    size: float = 20
    opacity: float = 100
    margin: float = 3
    border: float = 0
    color: str = "#FFFFFF"


def apply_stamp(image, stamp, logo):
    if stamp is None or not stamp.enabled:
        return image
    width, height = image.size
    short = min(width, height)
    margin = min(round(short * stamp.margin / 100), (short - 1) // 2)
    border = min(round(short * stamp.border / 100), (short - 2 * margin - 1) // 2)
    available = width - 2 * (margin + border), height - 2 * (margin + border)
    scale = min(short * stamp.size / (100 * max(logo.size)),
                available[0] / logo.width, available[1] / logo.height)
    artwork = logo.resize(tuple(max(1, round(axis * scale)) for axis in logo.size), LANCZOS)
    if border:
        art = Image.new("RGBA", (artwork.width + 2 * border, artwork.height + 2 * border))
        art.paste(artwork, (border, border))
        alpha = art.getchannel("A")
        # Expand the alpha mask in both axes using separable maximum filters.
        expanded = alpha.filter(ImageFilter.MaxFilter(2 * border + 1)) if border <= 4 else dilate(alpha, border)
        outline = Image.new("RGBA", art.size, ImageColor.getrgb(stamp.color))
        outline.putalpha(expanded)
        artwork = Image.alpha_composite(outline, art)
    if stamp.opacity != 100:
        artwork.putalpha(artwork.getchannel("A").point(
            lambda value: round(value * stamp.opacity / 100)))
    row, column = divmod(stamp.position, 3)
    x = (margin, (width - artwork.width) // 2, width - margin - artwork.width)[column]
    y = (margin, (height - artwork.height) // 2, height - margin - artwork.height)[row]
    result = image.copy()
    result.alpha_composite(artwork, (x, y))
    return result


def dilate(alpha, radius):
    # Max combines translated masks. Doubling coverage keeps large borders cheap.
    result = alpha
    for direction in ((1, 0), (0, 1)):
        covered = 0
        while covered < radius:
            step = min(covered * 2 + 1, radius - covered)
            dx, dy = (axis * step for axis in direction)
            for_mask = shift(result, dx, dy)
            result = ImageChops.lighter(ImageChops.lighter(result, for_mask), shift(result, -dx, -dy))
            covered += step
    return result


def shift(mask, dx, dy):
    result = Image.new("L", mask.size)
    result.paste(mask, (dx, dy))
    return result


class TransparentJPEG(ValueError):
    def __init__(self):
        super().__init__(tr("JPEG não aceita transparência. Escolha PNG, WebP ou um fundo sólido."))


def export_image(image, source, folder, fmt, quality, check_cancel, version="kc"):
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(tr("Selecione uma pasta de destino existente."))
    extension = FORMATS[fmt]
    path = folder / f"{source.stem[:120]}_{version}{extension}"
    if fmt == "JPEG":
        if image.getchannel("A").getextrema()[0] < 255:
            raise TransparentJPEG()
        image = image.convert("RGB")
    options = {} if fmt == "PNG" else {"quality": quality}
    fd, temporary = tempfile.mkstemp(prefix=".kc-", suffix=".tmp", dir=folder)
    os.close(fd)
    try:
        image.save(temporary, format=fmt.upper(), **options)
        check_cancel()
        for index in range(1, 10001):
            candidate = path if index == 1 else path.with_stem(f"{path.stem}_{index}")
            try:
                if os.name == "nt":
                    os.rename(temporary, candidate)
                else:
                    os.link(temporary, candidate)
                return candidate
            except FileExistsError:
                continue
        raise FileExistsError(tr("Limite de versões para este nome atingido."))
    finally:
        Path(temporary).unlink(missing_ok=True)

