from dataclasses import dataclass
from hashlib import file_digest
import logging
from pathlib import Path
import math
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic

from .i18n import tr

from .imaging import LANCZOS, check_memory, checked_size, open_image

MODELS = {
    "Anime / Ilustração": "realesrgan-x4plus-anime",
    "Fotografia / Geral": "realesrgan-x4plus",
    "AnimeVideoV3": "realesr-animevideov3",
}


OFFICIAL_ENGINE_DIR = Path(__file__).resolve().parents[1] / "engine"
OFFICIAL_ENGINE = OFFICIAL_ENGINE_DIR / "realesrgan-ncnn-vulkan.exe"
OFFICIAL_HASHES = {
    "models/realesr-animevideov3-x2.bin": "548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d",
    "models/realesr-animevideov3-x2.param": "b88ff4f00ebf019a7fdac17fdd45a7fd3665d37509efc5baf2e4da2e24420a04",
    "models/realesr-animevideov3-x3.bin": "548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d",
    "models/realesr-animevideov3-x3.param": "d1a5755008791d09b57e3425fc9dd0bd26b00fdf79c606210bc0e693f8230881",
    "models/realesr-animevideov3-x4.bin": "548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d",
    "models/realesr-animevideov3-x4.param": "850a248e7c14c27e5bd8cf7265113a9441036a7db63963bb8aa5169d788a435e",
    "models/realesrgan-x4plus-anime.bin": "fe01c269cfd10cdef8e018ab66ebe750cf79c7af4d1f9c16c737e1295229bacc",
    "models/realesrgan-x4plus-anime.param": "2b8fb6e0ae4d2d85704ca08c119a2f5ea40add4f2ecd512eb7f4cd44b6127ed4",
    "models/realesrgan-x4plus.bin": "713ee713b0353afaa27976f0563a64a5043bd70b9bd8936c2e26e25ebcdbcddf",
    "models/realesrgan-x4plus.param": "35330ececcea33b6c397a72548e788d5d53becee4734c50b7fada36e89f10a86",
    "realesrgan-ncnn-vulkan.exe": "07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c",
    "vcomp140.dll": "8f72ef2e483465444b2059fc6744d6cb22cd8d8a27f6fa56befd2a42dcd0f78b",
}


def verify_engine(path, model=None):
    directory = path.absolute().parent
    if directory.parent.name == "upscale" and directory.parent.parent.name == "components":
        from .components import verify_payload
        verify_payload(directory, "upscale")
        return
    if path.absolute() != OFFICIAL_ENGINE:
        return
    files = [path.name, "vcomp140.dll"]
    if model:
        files.extend(f"models/{model}.{extension}" for extension in ("param", "bin"))
    try:
        if any(dll.name.casefold() != "vcomp140.dll" for dll in OFFICIAL_ENGINE_DIR.glob("*.dll")):
            raise ValueError("DLL")
        for name in files:
            with (OFFICIAL_ENGINE_DIR / name).open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != OFFICIAL_HASHES[name]:
                    raise ValueError("SHA-256")
    except (OSError, ValueError, KeyError) as error:
        raise RuntimeError(tr("Falha na verificação do motor oficial.")) from error


class Cancelled(Exception):
    pass


def check_cancel(event):
    if event.is_set():
        raise Cancelled()


@dataclass(frozen=True)
class Engine:
    path: Path
    tile: int = 0
    gpu: int = -1

    @property
    def models(self):
        return self.path.parent / "models"

    def supports(self, model, factor):
        name = f"{model}-x{factor}" if model == MODELS["AnimeVideoV3"] else model
        return all((self.models / f"{name}.{ext}").is_file() for ext in ("param", "bin"))

    def plan(self, model, factor):
        native = (2, 3, 4) if model == MODELS["AnimeVideoV3"] else (4,)
        candidates = []
        for first in native:
            for second in (1, *native):
                if first * second >= factor and self.supports(model, first):
                    if second == 1 or self.supports(model, second):
                        candidates.append((first * second, second != 1, first, second))
        if not candidates:
            raise RuntimeError(tr("Os arquivos do modelo selecionado não estão disponíveis."))
        _, repeat, first, second = min(candidates, key=lambda item: (item[1], item[0], -item[2]))
        return (first, second) if repeat else (first,)

    def run(self, image, model, factor, cancel, progress):
        if not self.path.is_file():
            raise RuntimeError(tr("Selecione o executável Real-ESRGAN NCNN Vulkan."))
        target = checked_size(image.width * factor, image.height * factor)
        passes = self.plan(model, factor)
        with TemporaryDirectory(prefix="kc-scale-") as directory:
            root = Path(directory)
            current = image
            for index, native in enumerate(passes):
                check_cancel(cancel)
                # A Lanczos pre-resize on pass two avoids allocating an oversized native result.
                if index and (current.width * native > target[0] or current.height * native > target[1]):
                    intermediate = tuple(max(1, math.ceil(axis / native)) for axis in target)
                    current = current.resize(intermediate, LANCZOS)
                expected = checked_size(current.width * native, current.height * native)
                check_memory((expected, 2), (current.size, 1))
                model_file = f"{model}-x{native}" if model == MODELS["AnimeVideoV3"] else model
                verify_engine(self.path, model_file)
                source, result = root / "input.png", root / "output.png"
                result.unlink(missing_ok=True)
                current.save(source)
                args = [str(self.path), "-i", source.name, "-o", result.name, "-n", model,
                        "-s", str(native), "-m", "models", "-t", str(self.tile), "-j", "1:1:1"]
                if self.gpu >= 0:
                    args.extend(("-g", str(self.gpu)))
                run_process(args, root, self.models, cancel,
                            lambda percent: progress(min(99, round((100 * index + percent) / len(passes)))))
                current = open_image(result)
                if current.size != expected:
                    raise RuntimeError(tr("O motor retornou dimensões inesperadas: %1.", current.size))
            check_cancel(cancel)
            return current.resize(target, LANCZOS) if current.size != target else current


def run_process(args, root, models, cancel, progress):
    # Use a relative model path from the engine directory and absolute image paths.
    args[2], args[4] = str(root / args[2]), str(root / args[4])
    check_cancel(cancel)
    process = subprocess.Popen(args, cwd=models.parent, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    last_progress = monotonic()

    def consume():
        nonlocal last_progress
        trailing = b""
        try:
            while chunk := process.stdout.read1(4096):
                block = trailing + chunk
                parts = block.split(b"%")
                trailing = parts.pop()[-32:]
                for part in parts:
                    match = re.search(rb"([0-9]{1,3}(?:[.,][0-9]{1,6})?)$", part)
                    if match:
                        last_progress = monotonic()
                        progress(min(100, round(float(match[1].replace(b",", b".")))))
        finally:
            process.stdout.close()

    reader = Thread(target=consume, daemon=True)
    reader.start()
    try:
        while process.poll() is None:
            if cancel.wait(0.1):
                raise Cancelled()
            if monotonic() - last_progress >= 600:
                raise RuntimeError(tr("O processo externo excedeu o tempo limite."))
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        reader.join(timeout=1)
        logging.info("Real-ESRGAN (%s)", process.returncode)
    check_cancel(cancel)
    output = root / "output.png"
    if process.returncode or not output.is_file():
        detail = process.returncode
        raise RuntimeError(tr("Falha no Real-ESRGAN. Confira GPU, driver e modelos ou reduza o tile.\n%1", detail))


def find_engine(project):
    from .components import ComponentStore, ENGINE_NAME
    installed = ComponentStore(project).active("upscale")
    if installed is not None:
        return installed / ENGINE_NAME
    candidates = (
        project / "engine" / "realesrgan-ncnn-vulkan.exe",
        project / "realesrgan-ncnn-vulkan.exe",
    )
    return next((path for path in candidates if path.is_file()), candidates[0])


def parse_devices(output):
    return {int(index): name.strip() for index, name in
            re.findall(r"^\[(\d+) (.+?)\]\s+queueC=", output, re.MULTILINE)}


def probe_devices(path):
    if not path.is_file():
        return {}
    verify_engine(path)
    # The CLI enumerates Vulkan before rejecting an invalid index, without running inference.
    with TemporaryDirectory(prefix="kc-vulkan-") as directory:
        source, target = Path(directory) / "probe.png", Path(directory) / "out.png"
        from PIL import Image
        Image.new("RGB", (1, 1)).save(source)
        result = subprocess.run([str(path), "-i", str(source), "-o", str(target), "-g", "2147483647"],
                                cwd=path.parent, capture_output=True, timeout=10,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return parse_devices(result.stderr.decode("utf-8", errors="replace") +
                         "\n" + result.stdout.decode("utf-8", errors="replace"))


def resolve_device(devices, index, name):
    if index < 0:
        return -1, False
    if name and devices.get(index) != name:
        matching = [key for key, value in devices.items() if value == name]
        return (matching[0], False) if len(matching) == 1 else (-1, True)
    return (index, False) if index in devices else (-1, True)
