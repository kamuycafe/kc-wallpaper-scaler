"""Optional, offline U²-NetP inference and background compositing."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import file_digest, sha256
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from .i18n import tr

from .engine import check_cancel
from .imaging import LANCZOS

MODEL_SHA256 = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"


OFFICIAL_COMPONENT = Path(__file__).resolve().parents[1] / "components/background"
NATIVE_HASHES = Path(__file__).with_name("background_native.json")


@lru_cache(maxsize=64)
def matches_binary(path, signature, expected):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest() == expected


def verify_component(component):
    if component.parent.name == "background" and component.parent.parent.name == "components":
        from .components import verify_payload
        verify_payload(component, "background")
        return
    if component.absolute() != OFFICIAL_COMPONENT:
        return
    try:
        expected = json.loads(NATIVE_HASHES.read_text("utf-8"))
        binary_dirs = {(component / name).parent for name in expected}
        actual = {p.relative_to(component).as_posix(): p for parent in binary_dirs for p in parent.iterdir()
                  if p.suffix.lower() in {".dll", ".pyd", ".exe"}}
        if actual.keys() != expected.keys():
            raise ValueError
        for name, path in actual.items():
            info = path.stat()
            signature = (info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino)
            if not path.resolve().is_relative_to(component.resolve()) or not matches_binary(path, signature, expected[name]):
                raise ValueError
    except (OSError, ValueError) as error:
        raise RuntimeError(tr("Falha na verificação do componente de fundo.")) from error


def image_digest(image, cancel):
    digest = sha256(f"{image.mode}:{image.width}:{image.height}".encode())
    for y in range(0, image.height, 128):
        check_cancel(cancel)
        digest.update(image.crop((0, y, image.width, min(y + 128, image.height))).tobytes())
    return digest.hexdigest()


@dataclass(frozen=True)
class Segmenter:
    component: Path
    cache: Path

    @property
    def model(self):
        return self.component / "u2netp.onnx"

    def installed(self):
        return self.model.is_file() and (self.component / "site" / "onnxruntime").is_dir()

    def mask(self, image, cancel):
        check_cancel(cancel)
        if not self.installed():
            raise RuntimeError(tr("Instale Remoção de fundo em Baixar componentes."))
        if sha256(self.model.read_bytes()).hexdigest() != MODEL_SHA256:
            raise RuntimeError(tr("Modelo de fundo inválido. Confira a instalação do U²-NetP."))
        self.cache.mkdir(exist_ok=True)
        target = self.cache / f"{image_digest(image, cancel)}.png"
        if not target.is_file():
            with TemporaryDirectory(dir=self.cache, prefix="segmentar-") as directory:
                source, result = Path(directory) / "input.png", Path(directory) / "mask.png"
                reduced = image.resize((320, 320), LANCZOS)
                neutral = Image.new("RGB", reduced.size, (128, 128, 128))
                neutral.paste(reduced, mask=reduced.getchannel("A"))
                neutral.save(source)
                self.infer(source, result, cancel)
                check_cancel(cancel)
                result.replace(target)
            retained = sorted(self.cache.glob("*.png"), key=lambda path: path.stat().st_mtime_ns)
            for older in retained[:-64]:
                older.unlink(missing_ok=True)
        with Image.open(target) as mask:
            return mask.convert("L")

    def infer(self, source, result, cancel):
        check_cancel(cancel)
        verify_component(self.component)
        script = Path(__file__).with_name("segment_process.py")
        executable = Path(sys.executable)
        if executable.name.lower() == "pythonw.exe":
            executable = executable.with_name("python.exe")
        args = [str(executable), "-I", "-B", "-X", "utf8", str(script), str(self.component), str(source), str(result)]
        environment = dict(os.environ, ORT_DISABLE_TELEMETRY="1", PYTHONUTF8="1")
        deadline = monotonic() + 300
        # Discard raw process output rather than retain arbitrary bytes or paths.
        with subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
            try:
                while True:
                    check_cancel(cancel)
                    if monotonic() >= deadline:
                        raise RuntimeError(tr("O processo externo excedeu o tempo limite."))
                    try:
                        process.wait(timeout=.1)
                        break
                    except subprocess.TimeoutExpired:
                        continue
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        check_cancel(cancel)
        if process.returncode or not result.is_file():
            raise RuntimeError(tr("Falha na segmentação local U²-NetP.\n%1", process.returncode))
        logging.info("Segmentação local concluída (%s)", process.returncode)


def foreground(image, mask, *, in_place=False):
    output = image if in_place else image.copy()
    alpha = ImageChops.multiply(image.getchannel("A"), mask.resize(image.size, LANCZOS))
    output.putalpha(alpha)
    return output


def compose_background(image, mode, color):
    if mode != "solid":
        return image
    base = Image.new("RGBA", image.size, color)
    base.alpha_composite(image)
    return base
